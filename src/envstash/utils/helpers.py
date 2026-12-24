# helpers.py
import os
import sys
import subprocess
import hashlib
import getpass
import base64
import tempfile
import tomllib
from urllib.parse import urlsplit
from dotenv import dotenv_values
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".envstash")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.toml")


def _load_toml_config() -> dict:
    """Load global TOML config from CONFIG_PATH, or return {} if absent."""
    if not os.path.exists(CONFIG_PATH):
        return {}
    try:
        with open(CONFIG_PATH, "rb") as f:
            data = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise RuntimeError(f"❌ Failed to read config at {CONFIG_PATH}: {e}")
    return data if isinstance(data, dict) else {}


def get_config(env_key: str) -> str | None:
    """Resolve config key: shell env > ~/.envstash/config.toml > local .env."""
    value = os.getenv(env_key)
    if value is not None:
        return value

    toml_val = _load_toml_config().get(env_key.lower())
    if toml_val is not None:
        return str(toml_val)

    return dotenv_values(get_env_path()).get(env_key)


def get_repo_url():
    """Try to extract the repo URL from git config."""
    try:
        return (
            subprocess.check_output(
                ["git", "config", "--get", "remote.origin.url"],
                stderr=subprocess.DEVNULL,
            )
            .decode("utf-8")
            .strip()
        )
    except Exception:
        raise RuntimeError("❌ Not a git repo or no remote.origin.url found")


def get_env_path():
    """Return absolute path to .env in current working directory."""
    return os.path.join(os.getcwd(), ".env")

def legacy_normalize_repo_url(repo_url: str) -> str:
    """Previous 'owner/repo' normalization kept for backward-compatible fallback."""
    cleaned = repo_url.strip()
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    cleaned = cleaned.rstrip("/")

    # Already in 'owner/repo' format without protocol or host
    if "/" in cleaned and ":" not in cleaned and "://" not in cleaned:
        parts = cleaned.split("/")
        if len(parts) == 2:
            return f"{parts[0]}/{parts[1]}"

    # SSH format (e.g., git@github.com:owner/repo)
    if ":" in cleaned and not cleaned.startswith("http") and not cleaned.startswith("git://"):
        parts = cleaned.rsplit(":", 1)
        if len(parts) == 2:
            path = parts[1]
            path_parts = path.split("/")
            if len(path_parts) >= 2:
                return f"{path_parts[-2]}/{path_parts[-1]}"

    # HTTP/HTTPS/Git protocols
    if "/" in cleaned:
        path_parts = cleaned.split("/")
        if len(path_parts) >= 2:
            return f"{path_parts[-2]}/{path_parts[-1]}"

    return cleaned


def legacy_hash_repo_url(repo_url: str) -> str:
    """Return the legacy SHA-1 hash of the 'owner/repo' identifier."""
    normalized = legacy_normalize_repo_url(repo_url)
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()


def normalize_repo_url(repo_url: str) -> str:
    """Normalize a Git URL to a lowercased 'host/full/path' identifier (or shorthand)."""
    cleaned = repo_url.strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    cleaned = cleaned.rstrip("/")

    if "://" in cleaned:
        parsed = urlsplit(cleaned)
        host = (parsed.hostname or "").lower()
        path = parsed.path.strip("/").lower()
        if host and path:
            return f"{host}/{path}"
        return (path or host or cleaned).lower()

    # SCP-like SSH: [user@]host:org/repo (only when ':' precedes any '/')
    colon_idx = cleaned.find(":")
    slash_idx = cleaned.find("/")
    if colon_idx != -1 and (slash_idx == -1 or colon_idx < slash_idx):
        host_part, path_part = cleaned.split(":", 1)
        host = host_part.rsplit("@", 1)[-1].strip().lower()
        path = path_part.strip("/").lower()
        if host and path:
            return f"{host}/{path}"

    return cleaned.strip("/").lower()


def hash_repo_url(repo_url: str) -> str:
    """Return a SHA-1 hash of the normalized repository identifier."""
    normalized = normalize_repo_url(repo_url)
    return hashlib.sha1(normalized.encode("utf-8")).hexdigest()


def s3_key_candidates(repo_url: str) -> list[tuple[str, bool]]:
    """Return [(primary_key, False)] and optional (legacy_key, True) fallback."""
    primary = hash_repo_url(repo_url)
    legacy = legacy_hash_repo_url(repo_url)
    if legacy != primary:
        return [(primary, False), (legacy, True)]
    return [(primary, False)]


def write_secret_file(path: str, data: bytes, mode: int = 0o600) -> None:
    """Atomically write sensitive bytes to a non-symlink path with restricted permissions."""
    if os.path.islink(path):
        raise ValueError(f"Refusing to write through symlink: {path}")

    parent = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp_path = tempfile.mkstemp(prefix=".envstash-", dir=parent)
    try:
        with os.fdopen(fd, "wb") as f:
            os.fchmod(f.fileno(), mode)
            f.write(data)
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def get_password():
    """Prompt user for password securely."""
    password = getpass.getpass("Enter master password: ")
    if not password:
        raise ValueError("Password cannot be empty")
    return password


def get_fernet(password: str, salt: bytes = None) -> Fernet:
    """Derive a Fernet key from the password."""
    password_bytes = password.encode()
    if salt is None:
        salt_raw = get_config("FERNET_SALT")
        
        if salt_raw is None:
            print("❌ Error: FERNET_SALT not found in config or environment variables.")
            print("Tip: Run 'envstash init' or export FERNET_SALT in your shell.")
            sys.exit(1)

        salt = salt_raw.encode()

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password_bytes))
    return Fernet(key)


