import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FA_RE = re.compile(r"[\u0600-\u06FF]")


class TestLightweightAuditWebhookClient(unittest.TestCase):
    def test_40_repo_registry_and_zero_placeholder_bilingual_titles(self):
        reg = json.loads((ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
        repos = reg.get("repositories", reg) if isinstance(reg, dict) else reg
        self.assertEqual(len(repos), 40)
        q_items = json.loads((ROOT / "ledger/discussions-publication-queue.json").read_text(encoding="utf-8")).get("items", [])
        for it in q_items:
            self.assertNotIn("Registered Engineering Task", str(it.get("titleEn", "")))
            fa_words = [w for w in str(it.get("titleFa", "")).split() if FA_RE.search(w)]
            self.assertGreaterEqual(len(fa_words), 3, f"Missing Persian title on {it.get('canonicalId')}")


if __name__ == "__main__":
    unittest.main()
