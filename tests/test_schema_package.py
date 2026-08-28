from __future__ import annotations

import io
import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from austrac_reportkit.profiles import OFFICIAL_SMR_3_PACKAGE
from austrac_reportkit.schema_package import (
    SchemaPackageError,
    fetch_official_smr_package,
    find_smr_schema,
    verify_package,
)


class FakeResponse(io.BytesIO):
    def geturl(self) -> str:
        return OFFICIAL_SMR_3_PACKAGE


def make_zip(files: dict[str, bytes]) -> bytes:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return output.getvalue()


class SchemaPackageTests(unittest.TestCase):
    def test_fetch_records_and_verifies_provenance(self) -> None:
        payload = make_zip(
            {
                "schema/SMR-3-0.xsd": b"<xsd:schema xmlns:xsd='http://www.w3.org/2001/XMLSchema'/>",
                "README.txt": b"synthetic package fixture",
            }
        )
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "smr-v3.0"
            expected = hashlib.sha256(payload).hexdigest()
            with patch("urllib.request.urlopen", return_value=FakeResponse(payload)):
                manifest = fetch_official_smr_package(
                    destination,
                    expected_archive_sha256=expected,
                )

            self.assertEqual(2, len(manifest["files"]))
            self.assertEqual(
                "SMR-3-0.xsd",
                find_smr_schema(destination, expected_archive_sha256=expected).name,
            )
            self.assertEqual(
                manifest,
                verify_package(destination, expected_archive_sha256=expected),
            )

    def test_tampering_fails_verification(self) -> None:
        payload = make_zip({"SMR-3-0.xsd": b"<schema/>"})
        expected = hashlib.sha256(payload).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "smr-v3.0"
            with patch("urllib.request.urlopen", return_value=FakeResponse(payload)):
                fetch_official_smr_package(
                    destination,
                    expected_archive_sha256=expected,
                )
            find_smr_schema(
                destination,
                expected_archive_sha256=expected,
            ).write_text("tampered", encoding="utf-8")

            with self.assertRaises(SchemaPackageError):
                verify_package(destination, expected_archive_sha256=expected)

    def test_zip_slip_member_is_rejected(self) -> None:
        payload = make_zip({"../SMR-3-0.xsd": b"<schema/>"})
        expected = hashlib.sha256(payload).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "smr-v3.0"
            with patch("urllib.request.urlopen", return_value=FakeResponse(payload)):
                with self.assertRaises(SchemaPackageError):
                    fetch_official_smr_package(
                        destination,
                        expected_archive_sha256=expected,
                    )

    def test_unreviewed_archive_hash_is_rejected(self) -> None:
        payload = make_zip({"SMR-3-0.xsd": b"<schema/>"})
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "smr-v3.0"
            with patch("urllib.request.urlopen", return_value=FakeResponse(payload)):
                with self.assertRaisesRegex(SchemaPackageError, "release pin"):
                    fetch_official_smr_package(destination)

    def test_fetch_failure_points_to_browser_import_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "smr-v3.0"
            with patch("urllib.request.urlopen", side_effect=TimeoutError):
                with self.assertRaisesRegex(SchemaPackageError, "schema import"):
                    fetch_official_smr_package(destination)


if __name__ == "__main__":
    unittest.main()
