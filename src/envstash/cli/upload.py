# src/envstash/cli/upload.py
import base64
import os
from botocore.exceptions import ClientError
from envstash.utils.aws_client import get_s3_client, get_bucket_name
from envstash.utils.helpers import (
    get_repo_url,
    s3_key_candidates,
    get_password,
    get_fernet,
)


def _object_exists(s3, bucket: str, key: str) -> bool:
    """Return True if an S3 object exists, False on 404/NoSuchKey."""
    try:
        s3.head_object(Bucket=bucket, Key=key)
        return True
    except ClientError as e:
        code = e.response.get("Error", {}).get("Code")
        if code in ("404", "NoSuchKey"):
            return False
        raise


def upload_env(args):
    # Resolve repository URL
    repo_url = args.repo
    if not repo_url:
        try:
            repo_url = get_repo_url()
        except Exception as e:
            print(f"❌ Error: {e}")
            print("Tip: Run inside a git repository or supply the repository URL via --repo / -r flag.")
            return

    # Determine env file path
    env_path = os.path.abspath(args.file)
    if not os.path.exists(env_path):
        print(f"❌ No file found at: {env_path}")
        return

    candidates = s3_key_candidates(repo_url)
    key = candidates[0][0]

    try:
        s3 = get_s3_client()
        bucket = get_bucket_name()
    except Exception as e:
        print(f"❌ Error initializing S3 client: {e}")
        return

    try:
        primary_exists = _object_exists(s3, bucket, key)
        legacy_key = candidates[1][0] if not primary_exists and len(candidates) > 1 else None
        legacy_exists = _object_exists(s3, bucket, legacy_key) if legacy_key else False
    except ClientError as e:
        print(f"❌ Error checking existing secrets in S3: {e}")
        return
    except Exception as e:
        print(f"❌ Error checking existing secrets in S3: {e}")
        return

    yes = getattr(args, "yes", False)
    if primary_exists:
        if not yes:
            print(f"⚠️ Warning: Secrets already exist in S3 for {repo_url} (S3 key: {key}).")
            try:
                confirm = input("Are you sure you want to overwrite them? [y/N]: ").strip().lower()
            except EOFError:
                confirm = ""
            if confirm not in ("y", "yes"):
                print("❌ Upload aborted. Remote secrets not modified.")
                return
    elif legacy_exists:
        print(f"ℹ️ Legacy S3 key found for {repo_url} (legacy key: {legacy_key}).")
        if not yes:
            try:
                confirm = input(
                    f"Continue and save under the new host-scoped key ({key})? [y/N]: "
                ).strip().lower()
            except EOFError:
                confirm = ""
            if confirm not in ("y", "yes"):
                print("❌ Upload aborted. Remote secrets not modified.")
                return

    password = get_password()
    salt = os.urandom(16)
    salt_b64 = base64.b64encode(salt).decode("utf-8")
    fernet = get_fernet(password, salt)

    with open(env_path, "rb") as f:
        raw_data = f.read()

    encrypted_data = fernet.encrypt(raw_data)

    try:
        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=encrypted_data,
            Metadata={"salt": salt_b64},
        )
        print(f"✅ Uploaded {os.path.basename(env_path)} for {repo_url} (S3 key: {key})")
    except Exception as e:
        print(f"❌ Error uploading env file: {e}")
        return
