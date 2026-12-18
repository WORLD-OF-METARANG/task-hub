import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import synthesize_deep_engineering_discussions as synth  # noqa: E402


class TestDeepEngineeringDiscussions(unittest.TestCase):
    def test_every_queued_discussion_exceeds_350_prose_words_per_language_uncapped(self):
        q_doc = json.loads((ROOT / "ledger" / "discussions-publication-queue.json").read_text(encoding="utf-8"))
        self.assertIsNone(q_doc.get("max_prose_words_cap"))
        items = q_doc.get("items", [])
        self.assertGreaterEqual(len(items), 70)
        for it in items:
            w_en = synth.count_pure_prose_words(it["summaryEn"])
            w_fa = synth.count_pure_prose_words(it["summaryFa"])
            self.assertGreater(w_en, 350, f"{it['canonicalId']} EN prose words={w_en} <= 350")
            self.assertGreater(w_fa, 350, f"{it['canonicalId']} FA prose words={w_fa} <= 350")


if __name__ == "__main__":
    unittest.main()
