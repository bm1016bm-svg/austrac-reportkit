from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .models import Severity
from .profiles import PROFILES, get_profile
from .profiles import OFFICIAL_SMR_3_ARCHIVE_SHA256
from .renderers import render_result
from .schema_package import (
    SchemaPackageError,
    fetch_official_smr_package,
    find_smr_schema,
    import_official_smr_package,
    verify_package,
)
from .schema_diff import compare_schemas, render_schema_diff
from .validator import validate_report
from .xmlio import DEFAULT_MAX_BYTES, SafeXmlError


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="austrac-reportkit",
        description=(
            "Local pre-upload XML/XSD checks for AUSTRAC electronic reports. "
            "Report contents are not sent to an external service."
        ),
    )
    parser.add_argument("--version", action="version", version=f"austrac-reportkit {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="Validate an XML report with a supplied official XSD")
    validate.add_argument("report", type=Path, help="XML report path")
    validate.add_argument("--schema", required=True, type=Path, help="Official XSD path")
    validate.add_argument("--profile", choices=sorted(PROFILES), default="smr-3.0")
    validate.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    validate.add_argument("--output", type=Path, help="Write output instead of printing to stdout")
    validate.add_argument(
        "--fail-on",
        choices=("never", "info", "warning", "error"),
        default="error",
        help="Exit 2 at or above this severity (default: error)",
    )
    validate.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)

    diff = commands.add_parser("schema-diff", help="Compare two XSD structural inventories")
    diff.add_argument("old_schema", type=Path)
    diff.add_argument("new_schema", type=Path)
    diff.add_argument("--format", choices=("text", "json"), default="text")
    diff.add_argument("--output", type=Path)
    diff.add_argument("--fail-on-change", action="store_true")
    diff.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)

    profile = commands.add_parser("profile", help="Show a report profile and its source metadata")
    profile.add_argument("profile_id", choices=sorted(PROFILES), nargs="?", default="smr-3.0")
    profile.add_argument("--format", choices=("text", "json"), default="text")

    schema = commands.add_parser("schema", help="Fetch or verify the official SMR v3.0 package")
    schema_commands = schema.add_subparsers(dest="schema_command", required=True)
    fetch = schema_commands.add_parser("fetch", help="Download from the pinned AUSTRAC URL")
    fetch.add_argument("--destination", required=True, type=Path)
    fetch.add_argument("--expected-sha256", default=OFFICIAL_SMR_3_ARCHIVE_SHA256)
    import_schema = schema_commands.add_parser("import", help="Import a manually downloaded official ZIP")
    import_schema.add_argument("archive", type=Path)
    import_schema.add_argument("--destination", required=True, type=Path)
    import_schema.add_argument("--expected-sha256", default=OFFICIAL_SMR_3_ARCHIVE_SHA256)
    verify = schema_commands.add_parser("verify", help="Verify recorded package hashes")
    verify.add_argument("--destination", required=True, type=Path)
    verify.add_argument("--expected-sha256", default=OFFICIAL_SMR_3_ARCHIVE_SHA256)
    return parser


def _write(text: str, path: Path | None) -> None:
    if path is None:
        sys.stdout.write(text)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _validate(args: argparse.Namespace) -> int:
    if args.max_bytes < 1:
        raise ValueError("--max-bytes must be positive")
    result = validate_report(
        args.report,
        args.schema,
        profile_id=args.profile,
        max_bytes=args.max_bytes,
    )
    _write(render_result(result, args.format), args.output)
    if args.fail_on == "never":
        return 0
    threshold = Severity.from_name(args.fail_on)
    return 2 if any(item.severity >= threshold for item in result.diagnostics) else 0


def _schema_diff(args: argparse.Namespace) -> int:
    if args.max_bytes < 1:
        raise ValueError("--max-bytes must be positive")
    payload = compare_schemas(args.old_schema, args.new_schema, args.max_bytes)
    _write(render_schema_diff(payload, args.format), args.output)
    return 2 if args.fail_on_change and payload["summary"]["changes"] else 0


def _profile(args: argparse.Namespace) -> int:
    payload = get_profile(args.profile_id).to_dict()
    if args.format == "json":
        sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    else:
        for key, value in payload.items():
            sys.stdout.write(f"{key}: {value}\n")
    return 0


def _schema(args: argparse.Namespace) -> int:
    if args.schema_command == "fetch":
        manifest = fetch_official_smr_package(
            args.destination,
            expected_archive_sha256=args.expected_sha256,
        )
    elif args.schema_command == "import":
        manifest = import_official_smr_package(
            args.archive,
            args.destination,
            expected_archive_sha256=args.expected_sha256,
        )
    else:
        manifest = verify_package(
            args.destination,
            expected_archive_sha256=args.expected_sha256,
        )
        schema_path = find_smr_schema(
            args.destination,
            expected_archive_sha256=args.expected_sha256,
        )
        sys.stdout.write(
            json.dumps(
                {
                    "status": "verified",
                    "schema": str(schema_path),
                    "archive_sha256": manifest["archive"]["sha256"],
                    "files": len(manifest["files"]),
                },
                indent=2,
            )
            + "\n"
        )
        return 0

    if args.schema_command in {"fetch", "import"}:
        schema_path = find_smr_schema(
            args.destination,
            expected_archive_sha256=args.expected_sha256,
        )
        sys.stdout.write(
            json.dumps(
                {
                    "status": "installed_and_verified",
                    "destination": str(args.destination.resolve()),
                    "schema": str(schema_path),
                    "archive_sha256": manifest["archive"]["sha256"],
                    "files": len(manifest["files"]),
                },
                indent=2,
            )
            + "\n"
        )
        return 0
    raise SchemaPackageError("Unknown schema command.")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            return _validate(args)
        if args.command == "schema-diff":
            return _schema_diff(args)
        if args.command == "profile":
            return _profile(args)
        if args.command == "schema":
            return _schema(args)
    except (OSError, ValueError, SafeXmlError, SchemaPackageError) as exc:
        parser.error(str(exc))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
