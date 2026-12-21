import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import dispatch_forensic_bug_issues as disp  # noqa: E402


class TestForensicFourWaveDispatcher(unittest.TestCase):
    def test_4wave_partition_and_bilingual_target_issue_builder(self):
        manifest = json.loads((ROOT / "ledger" / "org-forensic-issues-manifest.json").read_text(encoding="utf-8"))
        self.assertFalse(manifest.get("mfl_cascade_auto_spawn_enabled"))

        openable = [it for it in manifest["issues"] if it["task_uid"] not in disp.ALREADY_CLOSED_FINDINGS]
        waves = disp.assign_four_waves(openable)
        self.assertEqual(len(waves), 4)
        self.assertEqual(sum(len(w["items"]) for w in waves), len(openable))
        self.assertTrue(all(it["severity"] == "CRITICAL" for it in waves[0]["items"]))
        self.assertTrue(all(it["severity"] == "HIGH" for it in waves[1]["items"]))
        self.assertTrue(all(it["severity"] == "HIGH" for it in waves[2]["items"]))
        self.assertTrue(all(it["severity"] in ("MEDIUM", "LOW") for it in waves[3]["items"]))

        sample_item = waves[0]["items"][0]
        repo_slug = sample_item.get("target_repo") or sample_item["sub_repo"].replace("WORLD-OF-METARANG/", "")
        built = disp.build_bilingual_target_issue(sample_item, disp.PARENT_TRACKER_MAP[repo_slug])
        self.assertIn(f"[{sample_item['task_uid']}]", built["title"])
        self.assertIn("رزومه بین الملل متن باز", built["title"])
        self.assertLessEqual(len(built["title"]), 256)
        for req_lbl in ("bug", "track:open-source", "tech:aligned", "stage:dispatched"):
            self.assertIn(req_lbl, built["labels"])
        self.assertIn("METARANG-HUB-META", built["body"])
        self.assertIn("arbiter:audit-engine", built["body"])

    def test_completed_dispatch_state_and_tasks_index_parity(self):
        manifest = json.loads((ROOT / "ledger" / "org-forensic-issues-manifest.json").read_text(encoding="utf-8"))
        state = json.loads((ROOT / "ledger" / "forensic-bug-dispatch-state.json").read_text(encoding="utf-8"))
        tasks_index = json.loads((ROOT / "ledger" / "tasks-index.json").read_text(encoding="utf-8"))

        self.assertFalse(state.get("mfl_cascade_auto_spawn_enabled"))
        self.assertEqual(len(state["dispatched"]), len(manifest["issues"]))
        self.assertEqual(state["summary"]["status_counts"]["FAILED"], 0)
        self.assertEqual(
            state["summary"]["status_counts"]["CREATED_AND_ATTACHED"]
            + state["summary"]["status_counts"]["SKIPPED_ALREADY_CLOSED"],
            len(manifest["issues"]),
        )

        indexed_uids = {t["task_uid"] for t in tasks_index["tasks"]}
        for item in manifest["issues"]:
            self.assertIn(item["task_uid"], indexed_uids, f"Missing {item['task_uid']} in ledger/tasks-index.json")


if __name__ == "__main__":
    unittest.main()
