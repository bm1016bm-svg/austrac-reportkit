from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lxml import html

from austrac_reportkit import validate_report
from austrac_reportkit.renderers import render_json, render_sarif, render_text

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
SCHEMA = FIXTURES / "schema" / "smr-3-0-minimal-test.xsd"
OFFICIAL_SCHEMA = (
    ROOT
    / "vendor"
    / "austrac"
    / "smr-v3.0"
    / "package"
    / "AUSTRAC-SMR-3-0"
    / "SMR-3-0.xsd"
)
OFFICIAL_SPEC_HTML = OFFICIAL_SCHEMA.with_name("SMR-3-0.html")


class ValidatorTests(unittest.TestCase):
    def validate(self, name: str):
        return validate_report(FIXTURES / "reports" / name, SCHEMA)

    def test_valid_synthetic_report_passes(self) -> None:
        result = self.validate("valid.xml")
        self.assertTrue(result.schema_valid)
        self.assertEqual([], result.diagnostics)
        self.assertEqual("preupload_checks_passed", result.status)

    def test_report_count_must_match_smr_elements(self) -> None:
        result = self.validate("wrong-count.xml")
        rule_ids = {item.rule_id for item in result.diagnostics}
        self.assertIn("XML-REPORT-COUNT-001", rule_ids)
        self.assertIn("XSD-VALIDATION-001", rule_ids)
        self.assertEqual("blocked", result.status)

    def test_filename_must_match_actual_basename(self) -> None:
        result = self.validate("wrong-filename.xml")
        self.assertIn("XML-FILENAME-001", {item.rule_id for item in result.diagnostics})

    def test_xxe_is_rejected_before_parsing(self) -> None:
        result = self.validate("xxe.xml")
        self.assertIn("XML-SECURITY-001", {item.rule_id for item in result.diagnostics})
        self.assertIsNone(result.schema_valid)

    def test_output_does_not_echo_sensitive_values(self) -> None:
        result = self.validate("sensitive.xml")
        rule_ids = {item.rule_id for item in result.diagnostics}
        self.assertTrue({"GFS-TFN-001", "GFS-WALLET-001", "GFS-PLACEHOLDER-001"}.issubset(rule_ids))
        for output in (render_text(result), render_json(result), render_sarif(result)):
            self.assertNotIn("SECRET-CUSTOMER-123", output)
            self.assertNotIn("123456782", output)
            self.assertNotIn("0x0123456789abcdef", output)

    def test_sarif_is_version_2_1_0(self) -> None:
        payload = json.loads(render_sarif(self.validate("wrong-count.xml")))
        self.assertEqual("2.1.0", payload["version"])
        rule_ids = {item["ruleId"] for item in payload["runs"][0]["results"]}
        self.assertIn("XML-REPORT-COUNT-001", rule_ids)
        self.assertIn("XSD-VALIDATION-001", rule_ids)

    @unittest.skipUnless(
        OFFICIAL_SCHEMA.is_file() and OFFICIAL_SPEC_HTML.is_file(),
        "official AUSTRAC package is not installed",
    )
    def test_official_xsd_1_1_accepts_official_sample(self) -> None:
        document = html.parse(str(OFFICIAL_SPEC_HTML))
        sample_blocks = document.xpath(
            "//a[@id='sample-report']/ancestor::div[contains(@class,'appendix')][1]//pre"
        )
        self.assertEqual(1, len(sample_blocks))
        with tempfile.TemporaryDirectory() as temp_dir:
            sample_path = Path(temp_dir) / "SMR2025071801.xml"
            sample_path.write_text(sample_blocks[0].text_content().strip(), encoding="utf-8")
            result = validate_report(sample_path, OFFICIAL_SCHEMA)

        rule_ids = {item.rule_id for item in result.diagnostics}
        self.assertNotIn("XSD-COMPILE-001", rule_ids)
        self.assertNotIn("XSD-VALIDATION-001", rule_ids)
        self.assertTrue(result.schema_valid)


if __name__ == "__main__":
    unittest.main()
