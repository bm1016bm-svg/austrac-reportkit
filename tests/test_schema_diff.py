from __future__ import annotations

import unittest
from pathlib import Path

from austrac_reportkit.schema_diff import compare_schemas

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "tests" / "fixtures" / "schema"


class SchemaDiffTests(unittest.TestCase):
    def test_detects_structural_changes_and_breaking_risk(self) -> None:
        result = compare_schemas(SCHEMAS / "old-test.xsd", SCHEMAS / "new-test.xsd")
        self.assertGreaterEqual(result["summary"]["changes"], 2)
        self.assertGreaterEqual(result["summary"]["potentially_breaking"], 1)
        self.assertIn("not a proof", result["limitations"])

    def test_same_schema_has_no_changes(self) -> None:
        result = compare_schemas(SCHEMAS / "old-test.xsd", SCHEMAS / "old-test.xsd")
        self.assertEqual(0, result["summary"]["changes"])


if __name__ == "__main__":
    unittest.main()
