# 💻 CLI Command Guide

This guide describes the usage, subcommands, flags, and safety prompts for the unified `envstash` CLI.

---

## 🚀 Overview

EnvStash registers a single `envstash` entrypoint in [pyproject.toml](../pyproject.toml):

| Command / Flag       | Description                                                                 |
| :------------------- | :-------------------------------------------------------------------------- |
| `envstash --help`    | Show top-level help and available subcommands.                              |
| `envstash --version` | Print the installed `envstash` version.                                     |
| `envstash init`      | Interactively configure AWS S3 credentials and create `~/.envstash/config.toml`. |
| `envstash upload`    | Encrypt and upload a local environment file to S3.                          |
| `envstash fetch`     | Download and decrypt an environment file from S3.                           |
| `envstash delete`    | Verify the master password and delete remote environment secrets from S3.   |
| `envstash uninstall` | Remove `~/.envstash/` and print the package-removal command.                |

You can also run any command without installing globally via `uvx envstash <command>`.

---

## ⚙️ `envstash init` — Initialize Configuration

Interactively prompts for your AWS S3 credentials and bucket settings, then writes the global config file at `~/.envstash/config.toml`.

### Usage

```bash
envstash init [-f | --force]
```

### Options & Flags

| Option | Long Flag | Default | Description                                                     |
| :----- | :-------- | :------ | :-------------------------------------------------------------- |
| `-f`   | `--force` | `False` | Overwrite an existing `~/.envstash/config.toml` without prompting. |

### Examples

```bash
# Run interactive setup (prompts before overwriting an existing config)
envstash init

# Overwrite an existing ~/.envstash/config.toml without confirmation
envstash init --force
```

---

## 📤 `envstash upload` — Upload Env

Encrypts a local environment file and uploads it to S3 under the SHA-1 hash of the host- and path-scoped normalized repository URL (`host/full/path`, lowercased). While new uploads always write to this key, `fetch` and `delete` still automatically fall back to legacy `owner/repo` keys.

### Usage

```bash
envstash upload [-f FILE] [-r REPO] [-y | --yes]
```

### Options & Flags

| Option      | Long Flag       | Default           | Description                                                                                            |
| :---------- | :-------------- | :---------------- | :----------------------------------------------------------------------------------------------------- |
| `-f <path>` | `--file <path>` | `.env`            | Path to the local file to encrypt.                                                                     |
| `-r <url>`  | `--repo <url>`  | _(Auto-detected)_ | Override Git remote URL (useful outside git repositories).                                             |
| `-y`        | `--yes`         | `False`           | Skip the overwrite confirmation prompt when secrets already exist in S3 (or a legacy key is detected). |

> Note: `-f` / `--file` continues to specify the input file path; use `-y` / `--yes` to bypass the overwrite prompt.

### ⚠️ Overwrite Safety Check

Before prompting for your master password, `envstash upload` checks whether secrets already exist in S3 for the repository (or under a legacy `owner/repo` key) and asks for confirmation before overwriting or creating a new key alongside a legacy entry.

Pass `-y` or `--yes` to bypass this prompt (useful for automated scripts).

### Examples

```bash
# Encrypt and upload the default .env from your git folder
envstash upload

# Encrypt and upload a staging env configuration
envstash upload -f .env.staging

# Overwrite existing remote secrets without prompting
envstash upload -y

# Upload a file using a custom repository identifier
envstash upload -f config.env -r "my-org/my-project"
```

---

## 📥 `envstash fetch` — Fetch Env

Downloads and decrypts environment files from S3, writing them to a local destination.

### Usage

```bash
envstash fetch [-r REPO] [-o OUTPUT] [-f | --force]
```

### Options & Flags

| Option      | Long Flag         | Default           | Description                                                      |
| :---------- | :---------------- | :---------------- | :--------------------------------------------------------------- |
| `-r <url>`  | `--repo <url>`    | _(Auto-detected)_ | Override Git remote URL to retrieve secrets for another project. |
| `-o <path>` | `--output <path>` | `.env`            | Destination path to save decrypted secrets.                      |
| `-f`        | `--force`         | `False`           | Overwrite the destination file without prompting.                |

### ⚠️ Overwrite Safety Check

By default, if the output file already exists, `envstash fetch` will ask for confirmation before writing to prevent accidental loss of local changes:

```text
⚠️ Warning: File already exists at: /path/to/.env
Are you sure you want to overwrite it? [y/N]:
```

Pass `-f` or `--force` to bypass this prompt (useful for automated scripts).

### Examples

```bash
# Decrypt and write to the local .env file (prompts if it exists)
envstash fetch

# Force download and overwrite without confirmation
envstash fetch -f

# Download secrets for a specific project into a custom output path
envstash fetch -r "assignment-sets/general-medical-rag" -o .env.prod
```

---

## 🗑️ `envstash delete` — Delete Env

Verifies the master password and deletes the encrypted secrets from S3.

### Usage

```bash
envstash delete [-r REPO] [-y | --yes]
```

### Options & Flags

| Option     | Long Flag      | Default           | Description                                                  |
| :--------- | :------------- | :---------------- | :----------------------------------------------------------- |
| `-r <url>` | `--repo <url>` | _(Auto-detected)_ | Override Git remote URL to delete another project's secrets. |
| `-y`       | `--yes`        | `False`           | Skip deletion safety confirmation prompt.                    |

### ⚠️ Delete Safety Confirmation

By default, before prompting for the password, `envstash delete` will ask for confirmation:

```text
⚠️ Are you sure you want to permanently delete secrets for <repo_url>? [y/N]:
```

Pass `-y` or `--yes` to skip this warning.

### Examples

```bash
# Delete default repo secrets (prompts for confirmation, then asks for master password)
envstash delete

# Delete secrets for a specific project skipping the confirmation warning
envstash delete -r "my-org/old-project" -y
```

---

## 🧹 `envstash uninstall` — Uninstall Configuration

Removes your local `~/.envstash/` configuration directory and prints the appropriate command to remove the `envstash` package based on how it was installed (`uv`, `pipx`, or `pip`).

### Usage

```bash
envstash uninstall [-y | --yes]
```

### Options & Flags

| Option | Long Flag | Default | Description                                        |
| :----- | :-------- | :------ | :------------------------------------------------- |
| `-y`   | `--yes`   | `False` | Skip confirmation prompt before removing config.   |

### Examples

```bash
# Remove ~/.envstash/ (with confirmation) and print package-removal command
envstash uninstall

# Remove ~/.envstash/ without prompting
envstash uninstall -y
```
