from __future__ import annotations

import hashlib
import json
import shutil
import stat
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import BinaryIO

from .profiles import (
    OFFICIAL_DOCUMENT_LIBRARY,
    OFFICIAL_SMR_3_ARCHIVE_SHA256,
    OFFICIAL_SMR_3_PACKAGE,
)


DEFAULT_PACKAGE_MAX_BYTES = 20 * 1024 * 1024
DEFAULT_UNPACKED_MAX_BYTES = 100 * 1024 * 1024
PROVENANCE_FILENAME = "provenance.json"


class SchemaPackageError(ValueError):
    pass


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _normalise_sha256(expected_sha256: str) -> str:
    expected = expected_sha256.strip().lower()
    if len(expected) != 64 or any(char not in "0123456789abcdef" for char in expected):
        raise SchemaPackageError("Expected archive SHA-256 must be 64 hexadecimal characters.")
    return expected


def _check_archive_pin(path: Path, expected_sha256: str) -> str:
    expected = _normalise_sha256(expected_sha256)
    actual = _sha256(path)
    if actual != expected:
        raise SchemaPackageError(
            "The AUSTRAC package SHA-256 does not match the reviewed release pin. "
            "Do not use the package until the upstream change has been reviewed."
        )
    return actual


def _safe_member_path(name: str) -> PurePosixPath:
    candidate = PurePosixPath(name.replace("\\", "/"))
    if candidate.is_absolute() or ".." in candidate.parts or not candidate.parts:
        raise SchemaPackageError("The ZIP contains an unsafe member path.")
    if ":" in candidate.parts[0]:
        raise SchemaPackageError("The ZIP contains an unsafe drive-qualified path.")
    return candidate


def _is_symlink(member: zipfile.ZipInfo) -> bool:
    mode = member.external_attr >> 16
    return stat.S_ISLNK(mode)


def _copy_limited(source: BinaryIO, target: BinaryIO, limit: int) -> int:
    written = 0
    while True:
        chunk = source.read(1024 * 1024)
        if not chunk:
            return written
        written += len(chunk)
        if written > limit:
            raise SchemaPackageError("Download exceeds the configured byte limit.")
        target.write(chunk)


def _download(url: str, target: Path, max_bytes: int) -> None:
    if url != OFFICIAL_SMR_3_PACKAGE:
        raise SchemaPackageError("Only the pinned AUSTRAC package URL is allowed.")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "AUSTRAC-ReportKit/0.4 (+local-schema-fetch)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response, target.open("wb") as output:
            final_url = response.geturl()
            if not final_url.startswith("https://www.austrac.gov.au/"):
                raise SchemaPackageError("The download redirected away from austrac.gov.au.")
            _copy_limited(response, output, max_bytes)
    except (TimeoutError, urllib.error.URLError, OSError) as exc:
        raise SchemaPackageError(
            "Could not download the official AUSTRAC schema package. "
            "Download it in a browser from the document library, then use 'schema import'."
        ) from exc


def _extract(archive: Path, destination: Path, max_unpacked_bytes: int) -> list[Path]:
    extracted: list[Path] = []
    total_size = 0
    try:
        package = zipfile.ZipFile(archive)
    except zipfile.BadZipFile as exc:
        raise SchemaPackageError("The downloaded file is not a valid ZIP archive.") from exc
    with package:
        members = package.infolist()
        if not members:
            raise SchemaPackageError("The downloaded ZIP is empty.")
        for member in members:
            relative = _safe_member_path(member.filename)
            if _is_symlink(member):
                raise SchemaPackageError("The ZIP contains a symbolic link.")
            total_size += member.file_size
            if total_size > max_unpacked_bytes:
                raise SchemaPackageError("The ZIP exceeds the configured uncompressed size limit.")
            output_path = destination.joinpath(*relative.parts)
            if member.is_dir():
                output_path.mkdir(parents=True, exist_ok=True)
                continue
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with package.open(member) as source, output_path.open("xb") as output:
                shutil.copyfileobj(source, output)
            extracted.append(output_path)
    return extracted


def fetch_official_smr_package(
    destination: Path,
    *,
    max_bytes: int = DEFAULT_PACKAGE_MAX_BYTES,
    max_unpacked_bytes: int = DEFAULT_UNPACKED_MAX_BYTES,
    expected_archive_sha256: str = OFFICIAL_SMR_3_ARCHIVE_SHA256,
) -> dict:
    if max_bytes < 1 or max_unpacked_bytes < 1:
        raise SchemaPackageError("Byte limits must be positive.")
    expected_archive_sha256 = _normalise_sha256(expected_archive_sha256)
    with tempfile.TemporaryDirectory(prefix="austrac-schema-") as temp_dir:
        archive = Path(temp_dir) / "SMR-v3.0-official.zip"
        _download(OFFICIAL_SMR_3_PACKAGE, archive, max_bytes)
        _check_archive_pin(archive, expected_archive_sha256)
        return _install_package_archive(
            archive,
            destination,
            max_unpacked_bytes=max_unpacked_bytes,
            acquisition="downloaded_from_pinned_official_url",
            expected_archive_sha256=expected_archive_sha256,
        )


def import_official_smr_package(
    archive: Path,
    destination: Path,
    *,
    max_bytes: int = DEFAULT_PACKAGE_MAX_BYTES,
    max_unpacked_bytes: int = DEFAULT_UNPACKED_MAX_BYTES,
    expected_archive_sha256: str = OFFICIAL_SMR_3_ARCHIVE_SHA256,
) -> dict:
    archive = archive.resolve()
    expected_archive_sha256 = _normalise_sha256(expected_archive_sha256)
    if not archive.is_file():
        raise SchemaPackageError("The supplied ZIP does not exist.")
    if archive.stat().st_size > max_bytes:
        raise SchemaPackageError("The supplied ZIP exceeds the configured byte limit.")
    _check_archive_pin(archive, expected_archive_sha256)
    return _install_package_archive(
        archive,
        destination,
        max_unpacked_bytes=max_unpacked_bytes,
        acquisition="manually_downloaded_archive",
        expected_archive_sha256=expected_archive_sha256,
    )


def _install_package_archive(
    archive: Path,
    destination: Path,
    *,
    max_unpacked_bytes: int,
    acquisition: str,
    expected_archive_sha256: str,
) -> dict:
    destination = destination.resolve()
    expected_archive_sha256 = _normalise_sha256(expected_archive_sha256)
    destination.mkdir(parents=True, exist_ok=True)
    existing = [path for path in destination.iterdir() if path.name != "README.md"]
    if existing:
        raise SchemaPackageError("Destination must be empty to prevent accidental overwrite.")
    with tempfile.TemporaryDirectory(prefix="austrac-schema-install-") as temp_dir:
        extract_root = Path(temp_dir) / "package"
        extract_root.mkdir()
        extracted = _extract(archive, extract_root, max_unpacked_bytes)
        schemas = [path for path in extracted if path.suffix.lower() == ".xsd"]
        if not schemas:
            raise SchemaPackageError("The official package contains no XSD file.")

        archive_target = destination / archive.name
        shutil.copy2(archive, archive_target)
        package_target = destination / "package"
        shutil.copytree(extract_root, package_target)
        file_records = []
        for source in sorted(extracted):
            relative = source.relative_to(extract_root)
            installed = package_target / relative
            file_records.append(
                {
                    "path": relative.as_posix(),
                    "bytes": installed.stat().st_size,
                    "sha256": _sha256(installed),
                }
            )
        provenance = {
            "manifest_version": "1.0",
            "source_page": OFFICIAL_DOCUMENT_LIBRARY,
            "source_url": OFFICIAL_SMR_3_PACKAGE,
            "acquisition": acquisition,
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
            "expected_archive_sha256": expected_archive_sha256.lower(),
            "archive": {
                "path": archive_target.name,
                "bytes": archive_target.stat().st_size,
                "sha256": _sha256(archive_target),
            },
            "files": file_records,
            "integrity_note": (
                "The archive matched the ReportKit release pin and the file hashes record the "
                "installed bytes. AUSTRAC does not publish a checksum on the document-library "
                "page, so this is not independent publisher attestation."
            ),
        }
        (destination / PROVENANCE_FILENAME).write_text(
            json.dumps(provenance, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return provenance


def verify_package(
    destination: Path,
    *,
    expected_archive_sha256: str = OFFICIAL_SMR_3_ARCHIVE_SHA256,
) -> dict:
    destination = destination.resolve()
    expected_archive_sha256 = _normalise_sha256(expected_archive_sha256)
    manifest_path = destination / PROVENANCE_FILENAME
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SchemaPackageError("A readable provenance.json is required.") from exc
    if manifest.get("source_url") != OFFICIAL_SMR_3_PACKAGE:
        raise SchemaPackageError("Manifest source URL is not the pinned AUSTRAC URL.")
    archive_record = manifest.get("archive", {})
    if manifest.get("expected_archive_sha256") != expected_archive_sha256.lower():
        raise SchemaPackageError("Manifest archive pin does not match the requested release pin.")
    records = [(destination, archive_record)] + [
        (destination / "package", record) for record in manifest.get("files", [])
    ]
    for root, record in records:
        relative = _safe_member_path(str(record.get("path", "")))
        target = root.joinpath(*relative.parts)
        if (
            not target.is_file()
            or target.stat().st_size != record.get("bytes")
            or _sha256(target) != record.get("sha256")
        ):
            raise SchemaPackageError("Package integrity verification failed.")
    return manifest


def find_smr_schema(
    destination: Path,
    *,
    expected_archive_sha256: str = OFFICIAL_SMR_3_ARCHIVE_SHA256,
) -> Path:
    verify_package(destination, expected_archive_sha256=expected_archive_sha256)
    candidates = sorted((destination / "package").rglob("*.xsd"))
    exact = [path for path in candidates if path.name.lower() == "smr-3-0.xsd"]
    if exact:
        return exact[0]
    if len(candidates) == 1:
        return candidates[0]
    raise SchemaPackageError("Could not identify a unique SMR v3.0 XSD in the package.")
