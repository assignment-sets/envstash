# 🔐 EnvStash

[Website](https://assignment-sets.github.io/envstash/) · [Installation guide](https://assignment-sets.github.io/envstash/installation/) · [PyPI](https://pypi.org/project/envstash/)

A secure, zero-knowledge CLI tool to encrypt and synchronize repository-specific environment (`.env`) files to an AWS S3 bucket.

EnvStash performs all cryptographic operations **locally** on your machine. Passwords and plaintext `.env` contents never leave your computer, while S3 stores encrypted ciphertext, a random salt, and a SHA-1 key derived from the normalized repository URL.

---

## 📦 Installation

### Via `uv` (Recommended)

```bash
uv tool install envstash
```

Or run commands directly without installing globally:

```bash
uvx envstash init
uvx envstash upload
uvx envstash fetch
uvx envstash delete
```

### Via `pipx`

```bash
pipx install envstash
```

### Via `pip`

```bash
pip install envstash
```

Once installed, run `envstash init`, `envstash upload`, `envstash fetch`, and `envstash delete` from any repository folder (or `envstash --help` / `envstash --version`).

---

## ⚙️ Configuration

Run `envstash init` to interactively configure your AWS S3 credentials and create `~/.envstash/config.toml`:

```bash
envstash init
```

Pass `-f` or `--force` to overwrite an existing `~/.envstash/config.toml` without prompting:

```bash
envstash init --force
```

### Manual Configuration (Fallback)

Alternatively, create `~/.envstash/config.toml` manually (or export the uppercase keys in your shell / local `.env`):

```toml
aws_access_key = "your_aws_access_key"
aws_secret_access_key = "your_aws_secret_access_key"
aws_default_region = "your_aws_region_here"
aws_s3_bucket_name = "your_s3_bucket_name_here"
fernet_salt = "your_legacy_salt_here"
```

*(Optional: `FERNET_SALT` is only needed as a fallback for decrypting legacy objects without salt metadata.)*

### Uninstalling

Remove your local configuration directory (`~/.envstash/`) and see the exact command to uninstall the package:

```bash
envstash uninstall
```

Pass `-y` or `--yes` to skip the confirmation prompt.

---

## 🛠️ Developer Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/assignment-sets/envstash.git
   cd envstash
   ```

2. Create your local S3 configuration file:

   ```bash
   cp .env.example .env
   ```

   *(Fill out the S3 access credentials and bucket settings inside `.env`.)*

3. Install in editable mode:

   ```bash
   uv tool install --editable --force .
   # or: pipx install --editable --force .
   ```

---

## 📂 Deep-Dive Documentation

- **[Architecture & System Overview](https://github.com/assignment-sets/envstash/blob/master/AGENT.md)**: Conceptual guide covering folder structures, scope, and configuration resolution hierarchy.
- **[CLI Reference Guide](https://github.com/assignment-sets/envstash/blob/master/docs/cli-guide.md)**: Full manual for `envstash init`, `upload`, `fetch`, `delete`, `uninstall`, safety flags, and overwrite protection.
- **[Authentication & Encryption Deep-Dive](https://github.com/assignment-sets/envstash/blob/master/docs/auth-and-encryption.md)**: Key derivation (PBKDF2), symmetric encryption (Fernet), and Mermaid sequence diagrams.
