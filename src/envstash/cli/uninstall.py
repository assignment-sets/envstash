import os
import shutil
import subprocess
import sys
from envstash.utils.helpers import CONFIG_DIR


def _detect_uninstall_command() -> tuple[str, bool]:
    """Return (command, detected) for uninstalling the envstash package."""
    checks = [
        ("uv", ["uv", "tool", "list"], "uv tool uninstall envstash"),
        ("pipx", ["pipx", "list", "--short"], "pipx uninstall envstash"),
    ]
    for binary, cmd, uninstall_cmd in checks:
        if not shutil.which(binary):
            continue
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if any("envstash" in line for line in result.stdout.splitlines()):
                return uninstall_cmd, True
        except (OSError, subprocess.SubprocessError, subprocess.TimeoutExpired):
            continue
    return "pip uninstall envstash", False


def uninstall_config(args):
    try:
        if not args.yes:
            confirm = (
                input(f"⚠️ Permanently delete EnvStash config at {CONFIG_DIR}? [y/N]: ")
                .strip()
                .lower()
            )
            if confirm not in ("y", "yes"):
                print("❌ Uninstall aborted.")
                return
    except (EOFError, KeyboardInterrupt):
        print("\n❌ Aborted.")
        sys.exit(130)

    if os.path.exists(CONFIG_DIR):
        try:
            shutil.rmtree(CONFIG_DIR)
            print(f"✅ Removed EnvStash config directory: {CONFIG_DIR}")
        except OSError as e:
            print(f"❌ Error removing {CONFIG_DIR}: {e}")
            sys.exit(1)
    else:
        print(f"ℹ️ No EnvStash config directory found at {CONFIG_DIR}.")

    uninstall_cmd, detected = _detect_uninstall_command()
    print("\nTo remove the EnvStash package itself, run:")
    print(f"  {uninstall_cmd}")
    if not detected:
        print(
            "  (Or 'uv tool uninstall envstash' / 'pipx uninstall envstash' if installed via uv or pipx.)"
        )
