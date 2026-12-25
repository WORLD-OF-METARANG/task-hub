import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import sync_master_sheets_ledgers as sheets_sync  # noqa: E402


class _FakeProc:
    def __init__(self, returncode: int = 0, stdout: bytes = b"{}") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = b""


class TestMediaCompletedCategoryMigration(unittest.TestCase):
    def test_update_live_github_discussion_passes_task_deliveries_category_id(self):
        captured_cmds: list[list[str]] = []

        def _fake_run(cmd, **_kwargs):
            captured_cmds.append(list(cmd))
            if len(captured_cmds) == 1:
                payload = json.dumps({"data": {"repository": {"discussion": {"id": "D_120"}}}}).encode("utf-8")
                return _FakeProc(0, payload)
            return _FakeProc(0, b'{"data":{"updateDiscussion":{"discussion":{"id":"D_120","number":120}}}}')

        item = {
            "canonicalId": "TASK:MR-AUDIT-REM-05",
            "uid": "MR-AUDIT-REM-05",
            "sheetRow": 108,
            "discussionNumber": 120,
            "categorySlug": "tasks",
            "eventKind": "TASK_DELIVERY",
            "badgePrefix": "OPEN TASK",
            "targetRepo": "task-hub",
            "specialistGithub": "hosseinqadiri",
            "citizenId": "HM-2000001",
            "baseScore": 775,
            "finalXp": 961,
            "qExec": 1.24,
            "titleEn": "[OPEN TASK] MR-AUDIT-REM-05: Audit remediation",
            "titleFa": "[MR-AUDIT-REM-05] ایمن‌سازی شاخه تسک‌هاب",
            "summaryEn": " ".join(f"word{i}" for i in range(360)),
            "summaryFa": " ".join(f"کلمه{i}" for i in range(360)),
        }

        with (
            patch.object(sheets_sync.subprocess, "run", side_effect=_fake_run),
            patch.object(sheets_sync, "resolve_discussion_category_id", return_value="DIC_kwDOWLHJMM4DNw-a"),
        ):
            ok = sheets_sync.update_live_github_discussion(120, item)

        self.assertTrue(ok)
        self.assertEqual(item["categorySlug"], "task-deliveries")
        self.assertEqual(item["badgePrefix"], "COMPLETED")
        self.assertTrue(item["titleEn"].startswith("[COMPLETED]"))
        self.assertTrue(item["titleFa"].startswith("[تکمیل‌شده]"))
        self.assertEqual(len(captured_cmds), 2)
        upd_cmd = captured_cmds[1]
        self.assertIn("categoryId=DIC_kwDOWLHJMM4DNw-a", upd_cmd)
        title_arg = next(a for a in upd_cmd if a.startswith("title="))
        self.assertTrue(title_arg.startswith("title=[COMPLETED] MR-AUDIT-REM-05:"))
        self.assertNotIn("[OPEN TASK]", title_arg)

    def test_row_108_in_discussions_queue_is_migrated_to_task_deliveries_and_bale_notified(self):
        q_doc = json.loads((ROOT / "ledger" / "discussions-publication-queue.json").read_text(encoding="utf-8"))
        row108 = next(
            it for it in q_doc.get("items", [])
            if it.get("canonicalId") == "TASK:MR-AUDIT-REM-05" and it.get("discussionNumber") == 120
        )
        self.assertEqual(row108.get("sheetRow"), 108)
        self.assertEqual(row108.get("categorySlug"), "task-deliveries")
        self.assertEqual(row108.get("badgePrefix"), "COMPLETED")
        self.assertEqual(row108.get("eventKind"), "TASK_DELIVERY")
        self.assertIs(row108.get("bale_notified"), True)


if __name__ == "__main__":
    unittest.main()
