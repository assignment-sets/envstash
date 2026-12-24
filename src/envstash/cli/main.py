import argparse
import importlib.metadata
import sys


def _get_version() -> str:
    try:
        return importlib.metadata.version("envstash")
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


def main():
    parser = argparse.ArgumentParser(
        prog="envstash",
        description="A secure, zero-knowledge CLI to encrypt and sync .env files with S3.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {_get_version()}",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser(
        "init",
        help="Initialize EnvStash configuration (~/.envstash/config.toml).",
    )
    init_parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Overwrite existing config without confirmation.",
    )

    upload_parser = subparsers.add_parser(
        "upload",
        help="Encrypt and upload a local environment file to S3.",
    )
    upload_parser.add_argument(
        "-f",
        "--file",
        default=".env",
        help="Path to the local env file (default: .env)",
    )
    upload_parser.add_argument(
        "-r",
        "--repo",
        help="Git repository URL (default: auto-detected from local git config)",
    )
    upload_parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip overwrite confirmation prompt if secrets already exist in S3.",
    )

    fetch_parser = subparsers.add_parser(
        "fetch",
        help="Download and decrypt environment secrets from S3.",
    )
    fetch_parser.add_argument(
        "-r",
        "--repo",
        help="Git repository URL (default: auto-detected from local git remote)",
    )
    fetch_parser.add_argument(
        "-o",
        "--output",
        default=".env",
        help="Path to save the decrypted env file (default: .env)",
    )
    fetch_parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Force overwrite of existing output file without confirmation",
    )

    delete_parser = subparsers.add_parser(
        "delete",
        help="Verify master password and delete environment secrets from S3.",
    )
    delete_parser.add_argument(
        "-r",
        "--repo",
        help="Git repository URL (default: auto-detected from local git remote)",
    )
    delete_parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip confirmation prompt before deleting",
    )

    uninstall_parser = subparsers.add_parser(
        "uninstall",
        help="Remove local EnvStash configuration and show package removal command.",
    )
    uninstall_parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip confirmation prompt before deleting config directory.",
    )

    args = parser.parse_args()

    try:
        if args.command == "init":
            from envstash.cli.init import init_config

            init_config(args)
        elif args.command == "upload":
            from envstash.cli.upload import upload_env

            upload_env(args)
        elif args.command == "fetch":
            from envstash.cli.fetch import fetch_env

            fetch_env(args)
        elif args.command == "delete":
            from envstash.cli.delete import delete_env

            delete_env(args)
        elif args.command == "uninstall":
            from envstash.cli.uninstall import uninstall_config

            uninstall_config(args)
    except KeyboardInterrupt:
        print("\n❌ Aborted.")
        sys.exit(130)
