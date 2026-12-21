import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import sync_master_sheets_ledgers as sheets_sync  # noqa: E402
import synthesize_deep_engineering_discussions as deep_synth  # noqa: E402


class TestMrMediaDedupAndRegressionGuard01(unittest.TestCase):
    def test_python_prose_generators_render_dynamic_repo_counts_without_hardcoded_chehel(self):
        repo_entry = {
            "ci_profile": "governance-hub",
            "layer": "core",
            "science_branch": "governance-task-ledger",
            "detected_stack": ["Cloudflare Workers", "Node.js", "Python"],
        }
        item = {
            "uid": "MR-SYNTHETIC-DYNAMIC-COUNT-TEST",
            "targetRepo": "task-hub",
            "titleEn": "Eliminate dual media syndication broadcast",
            "titleFa": "رفع ارسال دوگانه بسته خبری رسانه",
            "baseScore": 500,
        }
        task_meta = {
            "epic_uid": "EP-INFRA-00",
            "tier": "L3-advanced",
            "target_repo": "task-hub",
            "science_branch": "governance-task-ledger",
            "base_score": 500,
        }

        for n, fa_label in ((40, "۴۰ مخزنی"), (41, "۴۱ مخزنی"), (500, "۵۰۰ مخزنی")):
            en, fa = sheets_sync.synthesize_task_specific_bilingual_prose(
                item=item,
                repo_entry=repo_entry,
                completions=[],
                issue_data=None,
                task_meta=task_meta,
                active_repo_count=n,
            )
            self.assertIn(f"{n}-repository `WORLD-OF-METARANG` ecosystem", en)
            self.assertIn(f"زیست‌بوم {fa_label} `WORLD-OF-METARANG`", fa)
            self.assertIn(f"اکوسیستم {fa_label}", fa)
            self.assertNotIn("چهل مخزنی", fa)

            deep_item = dict(item)
            deep_synth.synthesize_item_longform(
                deep_item,
                tasks_by_uid={"MR-SYNTHETIC-DYNAMIC-COUNT-TEST": task_meta},
                completions_by_uid={},
                repos_by_slug={"task-hub": repo_entry},
                dna_edges=[],
                active_repo_count=n,
            )
            self.assertIn(f"{n}-repository `WORLD-OF-METARANG` ecosystem", deep_item["summaryEn"])
            self.assertIn(f"معماری یکپارچه {fa_label}", deep_item["summaryFa"])
            self.assertNotIn("چهل مخزنی", deep_item["summaryFa"])
            self.assertNotIn("۳۹ مخزنی", deep_item["summaryFa"])


if __name__ == "__main__":
    unittest.main()
