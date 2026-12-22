import copy
import unittest
from pathlib import Path
import sys

HUB_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HUB_ROOT / "scripts"))

import rebuild_ledgers as rl  # noqa: E402


class TestPath1Step4CControlPlane(unittest.TestCase):
    def test_build_science_resume_workflow_stages_verified_completions_and_has_gh006_pr_fallback(self):
        wf = (HUB_ROOT / ".github" / "workflows" / "build-science-resume.yml").read_text(encoding="utf-8")
        self.assertIn("group: task-hub-build-science-resume", wf)
        self.assertIn("cancel-in-progress: false", wf)
        self.assertIn("ledger/verified-completions.json", wf)
        self.assertIn("ledger/sheets", wf)
        self.assertIn("git fetch origin main", wf)
        self.assertIn("git rebase origin/main", wf)
        self.assertIn("chore/auto-rebuild-science-resume", wf)
        self.assertIn("pull-requests: write", wf)
        self.assertNotIn("git pull --rebase origin main", wf)

    def test_recalibrate_multi_repo_completions_is_idempotent_on_zero_xp_capped_entries(self):
        doc = {
            "schema_version": "2.1.0",
            "completions": [
                {
                    "task_uid": "MR-PATH1-STEP4B-TEST",
                    "target_repo": "ci-actions",
                    "citizen_id": "HM-2000001",
                    "github": "hosseinqadiri",
                    "base_score": 1500,
                    "q_exec": 1.24,
                    "final_score": 1860.0,
                },
                {
                    "task_uid": "MR-PATH1-STEP4B-TEST",
                    "target_repo": "task-hub",
                    "citizen_id": "HM-2000001",
                    "github": "hosseinqadiri",
                    "base_score": 1500,
                    "q_exec": 1.24,
                    "final_score": 0.0,
                },
            ],
        }
        tasks_doc = {"tasks": [{"task_uid": "MR-PATH1-STEP4B-TEST", "base_score": 1500}]}

        first = rl.recalibrate_multi_repo_completions(doc, tasks_doc)
        self.assertTrue(first["changed"])
        self.assertEqual(first["groups_recalibrated"], 1)
        snapshot = copy.deepcopy(doc)

        second = rl.recalibrate_multi_repo_completions(doc, tasks_doc)
        self.assertFalse(second["changed"])
        self.assertEqual(second["groups_recalibrated"], 0)
        self.assertEqual(doc, snapshot)


if __name__ == "__main__":
    unittest.main()
