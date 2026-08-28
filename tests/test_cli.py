from __future__ import annotations

import io
import hashlib
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

from austrac_reportkit.cli import main

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
SCHEMA = FIXTURES / "schema" / "smr-3-0-minimal-test.xsd"


class CliTests(unittest.TestCase):
    def invoke(self, args: list[str]) -> tuple[int, str]:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = main(args)
        return code, stdout.getvalue()

    def test_valid_report_returns_zero(self) -> None:
        code, output = self.invoke(["validate", str(FIXTURES / "reports" / "valid.xml"), "--schema", str(SCHEMA)])
        self.assertEqual(0, code)
        self.assertIn("preupload_checks_passed", output)

    def test_error_returns_two_and_json(self) -> None:
        code, output = self.invoke(["validate", str(FIXTURES / "reports" / "wrong-count.xml"), "--schema", str(SCHEMA), "--format", "json"])
        self.assertEqual(2, code)
        self.assertEqual("blocked", json.loads(output)["status"])

    def test_profile_exposes_published_status(self) -> None:
        code, output = self.invoke(["profile", "smr-3.0", "--format", "json"])
        self.assertEqual(0, code)
        self.assertEqual("published", json.loads(output)["status"])
        self.assertEqual(64, len(json.loads(output)["package_sha256"]))

    def test_schema_diff_can_fail_ci_on_change(self) -> None:
        code, output = self.invoke(["schema-diff", str(FIXTURES / "schema" / "old-test.xsd"), str(FIXTURES / "schema" / "new-test.xsd"), "--fail-on-change"])
        self.assertEqual(2, code)
        self.assertIn("potentially breaking", output)

    def test_output_file_is_written(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "report.sarif"
            code, output = self.invoke(["validate", str(FIXTURES / "reports" / "wrong-count.xml"), "--schema", str(SCHEMA), "--format", "sarif", "--output", str(target)])
            self.assertEqual(2, code)
            self.assertEqual("", output)
            self.assertEqual("2.1.0", json.loads(target.read_text(encoding="utf-8"))["version"])

    def test_manual_schema_import_is_verified(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "official.zip"
            with zipfile.ZipFile(archive, "w") as package:
                package.writestr("SMR-3-0.xsd", "<schema/>")
            destination = root / "cache"
            expected = hashlib.sha256(archive.read_bytes()).hexdigest()

            code, output = self.invoke([
                "schema", "import", str(archive), "--destination", str(destination),
                "--expected-sha256", expected,
            ])

            self.assertEqual(0, code)
            self.assertEqual("installed_and_verified", json.loads(output)["status"])
            self.assertTrue((destination / "provenance.json").is_file())


if __name__ == "__main__":
    unittest.main()
