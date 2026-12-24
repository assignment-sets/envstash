# aws_client.py
import boto3
from envstash.utils.helpers import get_config


def get_s3_client():
    """
    Creates and returns an S3 client using resolved config values.
    Required keys:
      - AWS_ACCESS_KEY
      - AWS_SECRET_ACCESS_KEY
      - AWS_DEFAULT_REGION
    """
    return boto3.client(
        "s3",
        aws_access_key_id=get_config("AWS_ACCESS_KEY"),
        aws_secret_access_key=get_config("AWS_SECRET_ACCESS_KEY"),
        region_name=get_config("AWS_DEFAULT_REGION"),
    )


def get_bucket_name():
    bucket = get_config("AWS_S3_BUCKET_NAME")
    if not bucket:
        raise RuntimeError("❌ AWS_S3_BUCKET_NAME is not set in config or env")
    return bucket
