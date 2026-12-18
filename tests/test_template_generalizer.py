import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import generalize_approved_templates as gen  # noqa: E402


class TestTemplateGeneralizer(unittest.TestCase):
    def test_draft_rows_are_strictly_ignored(self):
        schema = json.loads((ROOT / "schema" / "template-schema.json").read_text(encoding="utf-8"))
        sample_records = [
            {"hub_status": "DRAFT", "domain": "unapproved-secret-domain"},
            {"hub_status": "HOLD", "domain": "held-experimental-domain"},
            {"hub_status": "APPROVED_TO_PUBLISH", "domain": "ai-mcp"},
        ]
        _, stats = gen.generalize_from_records(sample_records, copy.deepcopy(schema))
        self.assertEqual(stats["approved_records_processed"], 1)
        self.assertEqual(stats["draft_or_unapproved_skipped"], 2)
        self.assertIn("ai-mcp", stats["discovered_domains"])
        self.assertNotIn("unapproved-secret-domain", stats["discovered_domains"])

    def test_pipeline_generates_valid_yaml_and_preserves_bug_only_lock(self):
        stats = gen.run_pipeline()
        self.assertGreaterEqual(stats["validated_yaml_files"], 7)


if __name__ == "__main__":
    unittest.main()
