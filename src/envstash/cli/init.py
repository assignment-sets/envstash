import base64
import getpass
import json
import os
import sys
from envstash.utils.helpers import CONFIG_DIR, CONFIG_PATH, write_secret_file


def init_config(args):
    if os.path.islink(CONFIG_PATH):
        print(f"❌ Refusing to write config through symlink: {CONFIG_PATH}")
        sys.exit(1)

    try:
        if os.path.lexists(CONFIG_PATH) and not args.force:
            confirm = (
                input(f"⚠️ Config already exists at {CONFIG_PATH}. Overwrite? [y/N]: ")
                .strip()
                .lower()
            )
            if confirm not in ("y", "yes"):
                print("❌ Init aborted. Existing config not modified.")
                return

        aws_access_key = input("Enter AWS_ACCESS_KEY: ").strip()
        aws_secret_access_key = getpass.getpass(
            "Enter AWS_SECRET_ACCESS_KEY (hidden): "
        ).strip()
        aws_default_region = input("Enter AWS_DEFAULT_REGION: ").strip()
        aws_s3_bucket_name = input("Enter AWS_S3_BUCKET_NAME: ").strip()
        fernet_salt = input(
            "Enter FERNET_SALT (optional, press Enter to auto-generate): "
        ).strip()
    except (EOFError, KeyboardInterrupt):
        print("\n❌ Aborted.")
        sys.exit(130)

    required = [
        ("AWS_ACCESS_KEY", aws_access_key),
        ("AWS_SECRET_ACCESS_KEY", aws_secret_access_key),
        ("AWS_DEFAULT_REGION", aws_default_region),
        ("AWS_S3_BUCKET_NAME", aws_s3_bucket_name),
    ]
    missing = [name for name, value in required if not value]
    if missing:
        print(f"❌ Missing required field(s): {', '.join(missing)}")
        sys.exit(1)

    all_fields = required + [("FERNET_SALT", fernet_salt)]
    invalid = [
        name
        for name, value in all_fields
        if any(ord(c) < 32 or ord(c) == 127 for c in value)
    ]
    if invalid:
        print(f"❌ Control characters are not allowed in: {', '.join(invalid)}")
        sys.exit(1)

    if not fernet_salt:
        fernet_salt = base64.urlsafe_b64encode(os.urandom(32)).decode("utf-8")
        print(f"ℹ️ Generated FERNET_SALT: {fernet_salt}")

    os.makedirs(CONFIG_DIR, mode=0o700, exist_ok=True)
    try:
        os.chmod(CONFIG_DIR, 0o700)
    except OSError:
        pass
    content = (
        f"aws_access_key = {json.dumps(aws_access_key, ensure_ascii=False)}\n"
        f"aws_secret_access_key = {json.dumps(aws_secret_access_key, ensure_ascii=False)}\n"
        f"aws_default_region = {json.dumps(aws_default_region, ensure_ascii=False)}\n"
        f"aws_s3_bucket_name = {json.dumps(aws_s3_bucket_name, ensure_ascii=False)}\n"
        f"fernet_salt = {json.dumps(fernet_salt, ensure_ascii=False)}\n"
    )
    try:
        write_secret_file(CONFIG_PATH, content.encode("utf-8"), 0o600)
    except (OSError, ValueError) as e:
        print(f"❌ Failed to save config to {CONFIG_PATH}: {e}")
        sys.exit(1)

    print(f"✅ Config saved to {CONFIG_PATH}")
    print(
        "Next steps: run 'envstash upload', 'envstash fetch', or 'envstash delete'."
    )
