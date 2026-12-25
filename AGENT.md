# 🔐 EnvStash Architecture

Welcome to **EnvStash**. This project is a secure CLI tool designed to encrypt, upload, fetch, and delete repository-specific environment (`.env`) files using an AWS S3 bucket.

This document serves as the high-level portal to help you understand the project scope, codebase directory structure, system architecture, and onboarding steps.

---

## 🎯 Project Scope & Core Design

The project solves the problem of sharing sensitive `.env` files across distributed developer teams without committing credentials to Git or storing plain text files in shared buckets.

### Key Architectural Choices:

1.  **Zero-Knowledge Remote Storage**: No master passwords, password hashes, or plaintext `.env` contents ever leave the local machine. S3 stores encrypted ciphertext and a random salt under an unsalted `SHA-1(host/full/path)` object key (so someone with bucket list access can probe whether a known repo URL exists in the bucket).
2.  **Symmetric Cryptography**: Files are encrypted locally using Fernet (AES-128 in CBC mode + HMAC-SHA256).
3.  **Dynamic Key Derivation**: Keys are derived locally from user-supplied passwords and random 16-byte salts using PBKDF2 (SHA-256, 480,000 iterations).
4.  **Generalized Repo Mapping**: S3 objects are keyed by the SHA-1 hash of the lowercased normalized Git repository path (`host/full/path`), enabling developers using different transport protocols (HTTPS, SSH, custom configs) to access the same shared secrets while avoiding cross-host and nested-group collisions (with legacy `owner/repo` fallback on `fetch`/`delete`).

---

## 🏗️ High-Level System Architecture

```mermaid
graph TB
    %% Styling
    classDef primary fill:#1e40af,stroke:#1d4ed8,stroke-width:2px,color:#fff;
    classDef secondary fill:#065f46,stroke:#047857,stroke-width:2px,color:#fff;
    classDef storage fill:#92400e,stroke:#b45309,stroke-width:2px,color:#fff;

    %% Nodes
    C[EnvStash CLI]:::primary
    G[Git Repo Config]:::primary
    L[".env File (Local)"]:::primary
    S3[AWS S3 Bucket]:::storage

    %% Links
    C -->|1. Normalize 'host/full/path'| G
    C -->|2. Encrypt/Decrypt Locally| L
    C -->|3. Upload/Download/Delete Ciphertext| S3
```

---

## 📂 Codebase Directory Structure

```text
envstash/
├── pyproject.toml              # Project dependencies & CLI entrypoint configuration
├── uv.lock                     # Lockfile for reproducible environment setup
├── AGENT.md                    # This onboarding guide
├── src/
│   └── envstash/
│       ├── __init__.py
│       ├── __main__.py         # 'python -m envstash' entrypoint
│       ├── cli/
│       │   ├── main.py         # Unified 'envstash' CLI dispatcher (--help, --version, subcommands)
│       │   ├── init.py         # 'envstash init' subcommand: interactive ~/.envstash/config.toml setup
│       │   ├── upload.py       # 'envstash upload' subcommand: local file encryption & upload
│       │   ├── fetch.py        # 'envstash fetch' subcommand: S3 download & local decryption
│       │   ├── delete.py       # 'envstash delete' subcommand: local verification & S3 deletion
│       │   └── uninstall.py    # 'envstash uninstall' subcommand: config removal & uninstall instructions
│       └── utils/
│           ├── aws_client.py   # Boto3 client initialization & S3 bucket helper
│           └── helpers.py      # Git URL parsing, hash generation, password prompts, and KDF
└── docs/
    ├── cli-guide.md            # Detailed CLI usage commands, flags, and options
    └── auth-and-encryption.md  # Detailed KDF key derivation steps & process flowcharts
```

---

## 🔑 Onboarding & Setup

Install the `envstash` CLI globally, then initialize your configuration.

### 1. Install & Initialize (Recommended)

Install the package (e.g., via `uv tool install envstash`, `pipx install envstash`, or `uv tool install --editable --force .` for local development), then run the interactive setup command to create `~/.envstash/config.toml`:

```bash
envstash init
```

Pass `-f` or `--force` to overwrite an existing `~/.envstash/config.toml`.

### 2. Manual Setup

If you prefer to configure manually:

1. Register the CLI globally: `uv tool install .` or `pipx install .`
2. Create the configuration directory at `~/.envstash/`.
3. Create a `config.toml` file inside it (`~/.envstash/config.toml`) containing the following lowercase TOML keys (uppercase keys also work in shell environment variables or a local project `.env` fallback):
   - `aws_access_key` & `aws_secret_access_key`: Credentials for AWS S3 access.
   - `aws_default_region`: S3 bucket region.
   - `aws_s3_bucket_name`: Target S3 bucket.
   - `fernet_salt` _(Optional fallback)_: Used only to decrypt older files that lack embedded salt metadata.

### 🗑️ Teardown / Uninstallation

To remove your local `~/.envstash/` folder and print the exact package-removal command for your install method:

```bash
envstash uninstall
```

Pass `-y` or `--yes` to skip the confirmation prompt.

---

## ⚙️ Configuration Resolution Hierarchy

When executing commands, the EnvStash CLI resolves its S3 storage credentials and keys from three potential sources. To prevent mixing environment contexts, the priority is strictly resolved in the following order:

```mermaid
graph TD
    A[1. Active Shell Environment] -->|Overrides| B[2. Global Config File]
    B -->|Fallback| C[3. Local Project .env]
```

1.  **Active Shell Environment Variables (Priority 1 - Highest)**:
    *   EnvStash reads its own uppercase keys (`AWS_ACCESS_KEY`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`, `AWS_S3_BUCKET_NAME`, `FERNET_SALT`) from the shell environment (for example, exported in `~/.bashrc` / `~/.zshrc`), and these take absolute precedence. It does not read `~/.aws/credentials`, AWS profiles, SSO, or `AWS_ACCESS_KEY_ID`.
2.  **Global Configuration File (Priority 2 - Medium)**:
    *   Stored in `~/.envstash/config.toml`. If shell variables are not present, keys are retrieved from here. This allows global CLI access without duplicating keys in project directories.
3.  **Local Project File (Priority 3 - Lowest)**:
    *   Stored in `.env` in the current working directory. Used as a **per-key** fallback when a key is not set in the shell environment or `~/.envstash/config.toml` (not only when the global config file is missing).

---

## 📂 Deep-Dive Documentation

For more specialized details, please refer to:

- **[CLI Reference Guide](docs/cli-guide.md)**: Exhaustive manual for CLI commands, flags, overwrite protection, and delete prompts.
- **[Authentication & Encryption Flow Guide](docs/auth-and-encryption.md)**: Deep-dive into KDF key derivation, cryptographic choices, S3 metadata format, and Mermaid sequence flows.
