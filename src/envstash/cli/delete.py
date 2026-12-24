# src/envstash/cli/delete.py
import base64
from botocore.exceptions import ClientError
from cryptography.fernet import InvalidToken
from envstash.utils.aws_client import get_s3_client, get_bucket_name
from envstash.utils.helpers import (
    get_repo_url,
    s3_key_candidates,
    get_password,
    get_fernet,
)


def delete_env(args):
    # Resolve repository URL
    repo_url = args.repo
    if not repo_url:
        try:
            repo_url = get_repo_url()
        except Exception as e:
            print(f"❌ Error: {e}")
            print("Tip: Run inside a git repository or supply the repository URL via --repo / -r flag.")
            return

    # Deletion safety prompt
    if not args.yes:
        confirm = input(f"⚠️ Are you sure you want to permanently delete secrets for {repo_url}? [y/N]: ").strip().lower()
        if confirm not in ("y", "yes"):
            print("❌ Delete aborted.")
            return

    try:
        s3 = get_s3_client()
        bucket = get_bucket_name()

        # 1. Download the encrypted payload from S3 (checking primary then legacy key)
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
            print(f"ℹ️ Matched legacy S3 key for {repo_url}.")

        encrypted_content = response["Body"].read()

        # Extract salt from S3 metadata
        metadata = response.get("Metadata", {})
        salt_b64 = metadata.get("salt")
        if salt_b64:
            salt = base64.b64decode(salt_b64)
        else:
            print("⚠️ Legacy object detected (no salt metadata). Falling back to local FERNET_SALT...")
            salt = None

        # 2. Get password and attempt to decrypt
        password = get_password()
        fernet = get_fernet(password, salt)

        try:
            fernet.decrypt(encrypted_content)
        except InvalidToken:
            print("❌ Incorrect password. Delete aborted.")
            return

        # 3. If decryption succeeds, proceed with deletion
        s3.delete_object(Bucket=bucket, Key=key)
        print(f"✅ Deleted .env for {repo_url}")

    except ClientError as e:
        if e.response.get("Error", {}).get("Code") in ("NoSuchKey", "404"):
            print(f"❌ No .env found in S3 for {repo_url}")
        else:
            print(f"❌ Error: {e}")
    except Exception as e:
        print(f"❌ Error deleting .env: {e}")
