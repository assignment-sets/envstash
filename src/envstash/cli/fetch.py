# src/envstash/cli/fetch.py
import base64
import os
from botocore.exceptions import ClientError
from cryptography.fernet import InvalidToken
from envstash.utils.aws_client import get_s3_client, get_bucket_name
from envstash.utils.helpers import (
    get_repo_url,
    s3_key_candidates,
    get_password,
    get_fernet,
    write_secret_file,
)


def fetch_env(args):
    # Resolve repository URL
    repo_url = args.repo
    if not repo_url:
        try:
            repo_url = get_repo_url()
        except Exception as e:
            print(f"❌ Error: {e}")
            print("Tip: Run inside a git repository or supply the repository URL via --repo / -r flag.")
            return

    output_path = os.path.abspath(args.output)

    # Refuse to write through a symlink
    if os.path.islink(output_path):
        print(f"❌ Error: Refusing to write through symlink: {output_path}")
        return

    # Overwrite safety check
    if os.path.lexists(output_path) and not args.force:
        print(f"⚠️ Warning: File already exists at: {output_path}")
        confirm = input("Are you sure you want to overwrite it? [y/N]: ").strip().lower()
        if confirm not in ("y", "yes"):
            print("❌ Fetch aborted. File not modified.")
            return

    try:
        s3 = get_s3_client()
        bucket = get_bucket_name()

        # 1. Download the encrypted data from S3 (checking primary then legacy key)
        response = None
        key = None
        is_legacy = False
        for candidate_key, candidate_is_legacy in s3_key_candidates(repo_url):
            try:
                response = s3.get_object(Bucket=bucket, Key=candidate_key)
                key = candidate_key
                is_legacy = candidate_is_legacy
                break
            except ClientError as e:
                if e.response.get("Error", {}).get("Code") in ("NoSuchKey", "404"):
                    continue
                raise

        if response is None:
            print(f"❌ No .env found in S3 for {repo_url}")
            return

        if is_legacy:
            print("ℹ️ Loaded legacy S3 key; re-run 'envstash upload' to migrate to the new host-scoped key.")

        encrypted_content = response["Body"].read()

        # Extract salt from S3 metadata
        metadata = response.get("Metadata", {})
        salt_b64 = metadata.get("salt")
        if salt_b64:
            salt = base64.b64decode(salt_b64)
        else:
            print("⚠️ Legacy object detected (no salt metadata). Falling back to local FERNET_SALT...")
            salt = None

        # 2. Get password and setup decryption
        password = get_password()
        fernet = get_fernet(password, salt)

        # 3. Decrypt the content
        try:
            decrypted_content = fernet.decrypt(encrypted_content)
        except InvalidToken:
            print("❌ Decryption failed: Invalid password or corrupted data.")
            return

        # 4. Write the decrypted content atomically with secure (600) permissions
        write_secret_file(output_path, decrypted_content, 0o600)

        print(f"✅ Fetched and decrypted {os.path.basename(output_path)} for {repo_url} (S3 key: {key})")

    except ClientError as e:
        if e.response.get("Error", {}).get("Code") in ("NoSuchKey", "404"):
            print(f"❌ No .env found in S3 for {repo_url}")
        else:
            print(f"❌ Error fetching .env: {e}")
    except Exception as e:
        print(f"❌ Error fetching .env: {e}")
