"""M0.4 Regression Suite: v2.9.0 Preflight Parity, Forensic Closure Sync (Q-193) & Heartbeat Watchdog (Q-194)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import automation_heartbeat_monitor as ahm  # noqa: E402
import metarang_preflight as pf  # noqa: E402
import reconcile_forensic_bug_closures as rfbc  # noqa: E402
from sheets_compiler.extended_tabs import build_forensic_bugs_rows  # noqa: E402


class TestM0Step4SheetsAndHeartbeat(unittest.TestCase):
    def test_preflight_resolves_v290_18_laws_and_66_arbiter_codes(self):
        has_local_specs = (HUB_ROOT.parent / "executive-specs" / "constitution" / "governance-constitution.json").is_file()
        brief = pf.build_preflight_brief(["task-hub"], org_root=HUB_ROOT.parent, live_leases=False, allow_network=not has_local_specs)
        law_ids = {lw["law_id"] for lw in brief["active_laws"]}
        self.assertGreaterEqual(len(law_ids), 18)
        for lid in ("GOV-BUGFIRST-16", "GOV-TEAMS-17", "GOV-MILESTONE-18"):
            self.assertIn(lid, law_ids)
        for code in ("BUG-01", "BUG-04", "TEAM-01", "TEAM-03", "MILE-01", "MILE-04"):
            self.assertIn(code, brief["registered_arbiter_rule_codes"])

    def test_q193_forensic_bugs_rows_reconcile_verified_and_github_closed(self):
        forensic_doc = {
            "issues": [
                {"finding_id": "SEC-CI-01", "task_uid": "MR-FIX-CIACTI-SEC-CI-01", "target_repo": "ci-actions"},
                {"finding_id": "SEC-CI-02", "task_uid": "MR-FIX-CIACTI-SEC-CI-02", "target_repo": "ci-actions"},
                {"finding_id": "SEC-AE-01", "task_uid": "MR-FIX-AUDITE-SEC-AE-01", "target_repo": "audit-engine"},
                {"finding_id": "SEC-OPEN-99", "task_uid": "MR-FIX-OPEN-99", "target_repo": "web-nextjs"},
            ]
        }
        dispatch_doc = {
            "dispatched": {
                "MR-FIX-CIACTI-SEC-CI-01": {"status": "CREATED_AND_ATTACHED"},
                "MR-FIX-CIACTI-SEC-CI-02": {"status": "CREATED_AND_ATTACHED", "github_issue_state": "CLOSED"},
                "MR-FIX-AUDITE-SEC-AE-01": {"status": "CREATED_AND_ATTACHED"},
                "MR-FIX-OPEN-99": {"status": "CREATED_AND_ATTACHED"},
            }
        }
        acc_doc = {"records": [{"task_uid": "MR-FIX-AUDITE-SEC-AE-01", "remediation_status": "SELF_REMEDIATED"}]}
        comp_doc = {"completions": [{"task_uid": "MR-FIX-CIACTI-SEC-CI-01"}]}
        rows = {r[0]: r for r in build_forensic_bugs_rows(forensic_doc, dispatch_doc, acc_doc, {}, {}, comp_doc=comp_doc, tasks_doc={})}
        self.assertEqual(rows["SEC-CI-01"][7], "COMPLETED")
        self.assertEqual(rows["SEC-CI-01"][8], "Closed / Verified")
        self.assertEqual(rows["SEC-CI-02"][7], "COMPLETED")
        self.assertEqual(rows["SEC-AE-01"][7], "SELF_REMEDIATED")
        self.assertEqual(rows["SEC-AE-01"][8], "75% Self-Remediated")
        self.assertEqual(rows["SEC-OPEN-99"][7], "CREATED_AND_ATTACHED")

    def test_q193_reconcile_closures_preserves_dispatch_checkpoint_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ledger").mkdir()
            (root / "ledger/forensic-bug-dispatch-state.json").write_text(
                json.dumps({"dispatched": {"MR-FIX-CIACTI-SEC-CI-02": {"status": "CREATED_AND_ATTACHED", "target_repo": "ci-actions", "sub_issue_number": 26}}}),
                encoding="utf-8",
            )
            (root / "ledger/tasks-index.json").write_text(
                json.dumps({"tasks": [{"task_uid": "MR-FIX-CIACTI-SEC-CI-02", "stage": "dispatched"}]}),
                encoding="utf-8",
            )
            (root / "ledger/verified-completions.json").write_text(json.dumps({"completions": []}), encoding="utf-8")
            (root / "ledger/accountability-log.json").write_text(json.dumps({"records": []}), encoding="utf-8")
            res = rfbc.reconcile_closures(root, gh_closed_override={"MR-FIX-CIACTI-SEC-CI-02": "2026-12-25T09:00:00Z"})
            self.assertEqual(res["updated_dispatch_count"], 1)
            saved = json.loads((root / "ledger/forensic-bug-dispatch-state.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["dispatched"]["MR-FIX-CIACTI-SEC-CI-02"]["status"], "CREATED_AND_ATTACHED")
            self.assertEqual(saved["dispatched"]["MR-FIX-CIACTI-SEC-CI-02"]["github_issue_state"], "CLOSED")

    def test_q194_heartbeat_evaluator_and_hmac_signature(self):
        spec = {
            "bale_audit_group_id": "6129972728",
            "monitors": [
                {"id": "HB-1", "repo": "task-hub", "workflow": "ok.yml", "max_age_hours": 3.0, "critical": True},
                {"id": "HB-2", "repo": "audit-engine", "workflow": "stale.yml", "max_age_hours": 2.0, "critical": True},
            ],
        }
        now = datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc)
        runs = {
            "task-hub/ok.yml": [{"status": "completed", "conclusion": "success", "updated_at": "2026-12-25T09:30:00Z", "html_url": "https://example/1"}],
            "audit-engine/stale.yml": [{"status": "completed", "conclusion": "success", "updated_at": "2026-12-25T05:00:00Z", "html_url": "https://example/2"}],
        }
        rep = ahm.evaluate_heartbeats(spec, runs, now_dt=now)
        self.assertFalse(rep["ok"])
        self.assertEqual(rep["status"], "DEGRADED")
        self.assertEqual(rep["degraded_count"], 1)
        ts_str, sig = ahm.sign_hmac_payload(b'{"ok":false}', "test-secret", ts=1700000000)
        self.assertEqual(ts_str, "1700000000")
        self.assertTrue(sig.startswith("sha256="))


    def test_bot_1001_profile_restored_and_protected_in_resume_workflow(self):
        self.assertTrue((HUB_ROOT / "contributors/profiles/BOT-1001.md").is_file())
        wf = (HUB_ROOT / ".github/workflows/build-science-resume.yml").read_text(encoding="utf-8")
        self.assertIn("schema/bots/*.json", wf)

if __name__ == "__main__":
    unittest.main()
