"""Regression Lock Suite for MR-FIX-TH-PERSISTENT-SHEET-TRUTH-01 (<= 122 LOC, AE-MOD-01)."""
from __future__ import annotations

import json, subprocess, sys, unittest
from pathlib import Path
from unittest import mock

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import compile_sheets_manifest as csm  # noqa: E402
import dao_prompt_discussions as dpd  # noqa: E402
from sheets_compiler.core_tabs import resolve_latest_audit_version  # noqa: E402
from sheets_compiler.github_parity_backfill import run_github_parity_backfill  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402
from sheets_compiler.tab_top_monitors import TABULAR_MONITOR_SPECS  # noqa: E402


class TestM17PersistentSheetTruth(unittest.TestCase):
    def test_loc_caps_strict_lf_and_zero_hardcoded_r3_in_compiler(self) -> None:
        caps = (
            ("scripts/compile_sheets_manifest.py", 124),
            ("scripts/dao_prompt_discussions.py", 124),
            ("scripts/sheets_compiler/github_parity_backfill.py", 124),
            ("scripts/sheets_compiler/tab_top_monitors.py", 124),
            ("scripts/sheets_compiler/matrix_merger.py", 200),
            ("tests/test_m17_persistent_sheet_truth.py", 122),
        )
        for rel, cap in caps:
            raw = (HUB_ROOT / rel).read_bytes()
            self.assertNotIn(b"\r", raw, rel)
            txt = raw.decode("utf-8")
            self.assertLessEqual(len(txt.splitlines()), cap, f"{rel} > {cap} LOC")
        for rel in ("ledger/audit-summary-latest.json", "scripts/sheets_compiler/core_tabs.py", "scripts/sheets_compiler/matrix_merger.py", "scripts/sync_master_sheets_ledgers.py"):
            self.assertNotIn("AUDIT-v2026.12.19-R3", (HUB_ROOT / rel).read_text(encoding="utf-8"), rel)
        self.assertEqual(resolve_latest_audit_version("AUDIT-v2026.12.19-R3", "AUDIT-v2026.12.28-R4"), "AUDIT-v2026.12.28-R4")

    def test_monotonic_dao_vote_guard_and_live_matrix_preservation(self) -> None:
        prev_p = {
            "prompt_id": "PROMPT-GOV-WAVE-03", "wave_id": "GOV-WAVE-03", "expires_at_utc": "2026-12-30T19:08:58Z",
            "votes": [{"vote_id": "VOTE-GOV-WAVE-03-HOSSEINQADIRI", "github_voter": "hosseinqadiri", "vote_direction": "APPROVE", "effective_vote_units": 76, "voted_at_utc": "2026-12-30T11:37:47Z", "developer_plus": True}],
        }
        empty_tallied = {**prev_p, "votes": [], "voter_count": 0, "total_net_units": 0, "developer_plus_net_units": 0, "verdict": "PENDING_24H_DAO_VOTE"}
        merged = dpd.merge_monotonic_dao_prompt(prev_p, empty_tallied)
        self.assertEqual((merged["voter_count"], merged["total_net_units"], merged["verdict"]), (1, 76, "FINAL_DAO_APPROVED"))

        dao_doc = json.loads((HUB_ROOT / "ledger/dao_prompt_votes.json").read_text(encoding="utf-8"))
        total_net = sum(int((p or {}).get("total_net_units") or 0) for p in (dao_doc.get("prompts") or {}).values())
        self.assertGreaterEqual(total_net, 304)

        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        dao_spec = next(t for t in contract["tabs"] if t["tab_id"] == "dao_prompt_votes")
        dao_payload = json.loads((HUB_ROOT / dao_spec["data_path"]).read_text(encoding="utf-8"))
        extra_live = [dao_spec["headers"], ["VOTE-GOV-WAVE-04-EXTRA", "PROMPT-GOV-WAVE-04", "GOV-WAVE-04", "https://github.com/WORLD-OF-METARANG/dao-governance/discussions/21", "hosseinqadiri", "HM-2000001", "CACHED_LIVE_VERIFIED", 41899, "L6 (Merchant)", 76, "APPROVE", "=J3", "2026-12-31T00:00:00Z"]]
        mat = compute_tab_matrix(dao_spec, dao_payload, extra_live, [])
        self.assertIn("VOTE-GOV-WAVE-04-EXTRA", [r[0] for r in mat[2:]])

    def test_issues_queue_e2_100pct_sum_repojoin_remap_and_w3c_hm2000011_persistence(self) -> None:
        e2 = TABULAR_MONITOR_SPECS["issues_queue"][1][4]
        for tok in ("COMPLETED", "IN_HUB", "SCHEDULED", "DRAFT", "Active=", "MAX(0,tot-c-h-s-d)"):
            self.assertIn(tok, e2)
        m2 = TABULAR_MONITOR_SPECS["remediation_waves"][1][12]
        self.assertIn("WavePRs=", m2)
        self.assertIn("TopWave=", m2)

        tasks = {t["task_uid"]: t for t in json.loads((HUB_ROOT / "ledger/tasks-index.json").read_text(encoding="utf-8"))["tasks"]}
        for uid in ("MR-MODULES-00", "MR-RESPAWN-01", "MR-AVATAR-DL-02", "MR-MINIMAP-03", "MR-DAYNIGHT-04", "MR-CAMERA-05"):
            self.assertIn(uid, tasks)
            self.assertEqual((tasks[uid].get("citizen_id"), tasks[uid].get("assignee_github")), ("HM-2000011", "benyamindeveloper"))
        for uid in ("MR-FIX-GBR-ATOMIC-KV-ALERT-DEDUP-01", "MR-FIX-CM-PR271-SETUP-DB-AND-DATA14-01", "MR-FIX-FLEET-ISSUE-GUARD-CALLER-SYNC-AND-IQ-ERR-01"):
            self.assertIn(uid, tasks)

        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        iq_spec = next(t for t in contract["tabs"] if t["tab_id"] == "issues_queue")
        iq_payload = json.loads((HUB_ROOT / iq_spec["data_path"]).read_text(encoding="utf-8"))
        hdrs = iq_spec["headers"]
        stale_row = [""] * len(hdrs)
        stale_row[0], stale_row[4], stale_row[7], stale_row[31] = "MR-PERF-K6-04", "DRAFT", "WORLD-OF-METARANG/perf-k6-agent", "DRAFT staged"
        merged_iq = compute_tab_matrix(iq_spec, iq_payload, [hdrs, stale_row], [], active_repo_count=42)
        hit = next(r for r in merged_iq[2:] if r[0] == "MR-PERF-K6-04")
        self.assertEqual((hit[7], hit[31]), ("WORLD-OF-METARANG/audit-engine", ""))

    def test_automations_registry_90_workflows_capture3d_and_live_harvester_flag(self) -> None:
        areg = json.loads((HUB_ROOT / "ledger/automations-registry.json").read_text(encoding="utf-8"))
        by_id = {x["auto_id"]: x for x in areg["items"]}
        for aid in ("AUTO-086", "AUTO-087", "AUTO-088", "AUTO-089", "AUTO-090"):
            self.assertIn(aid, by_id)
        cap_wf = (HUB_ROOT / ".github/workflows/capture-3d-preview.yml").read_text(encoding="utf-8")
        self.assertIn("owner: ${{ github.repository_owner }}", cap_wf)
        self.assertIn("--force-with-lease", cap_wf)
        self.assertNotIn("||" + " true", cap_wf)
        core_wf = (HUB_ROOT / ".github/workflows/metarang-core.yml").read_text(encoding="utf-8")
        self.assertIn("github.event.issue.number || github.event.discussion.number", core_wf)
        with mock.patch.object(csm, "harvest_execution_failures", return_value={"records": []}) as m_harv, mock.patch.dict("os.environ", {"GH_TOKEN": "tok-test"}):
            csm.compile_sheets_manifest(HUB_ROOT.parent, allow_network=False, check_only=True)
            self.assertFalse(m_harv.call_args.kwargs["allow_network"])
        self.assertEqual(run_github_parity_backfill(HUB_ROOT, offline=True)["ok"], True)
        for wf in ("capture-3d-preview.yml", "sync-master-google-sheet.yml", "validate-task-schema.yml"):
            self.assertEqual(subprocess.run(["python3", "-c", f"import yaml; yaml.safe_load(open('.github/workflows/{wf}'))"], cwd=HUB_ROOT).returncode, 0)

    def test_bot1002_parity_accepts_live_worker_fbt_upserts(self) -> None:
        from sheets_compiler.bot1002_parity_engine import evaluate_16tab_parity

        fbt_rows = json.loads((HUB_ROOT / "ledger/sheets/forensic_bugs_tracker.json").read_text(encoding="utf-8"))["rows"]
        hdrs = next(t["headers"] for t in json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))["tabs"] if t["tab_id"] == "forensic_bugs_tracker")
        live_fbt = [hdrs, ["📊 BOT-1002-MONITOR", str(len(fbt_rows))]] + fbt_rows[1:] + [["FIX-LIVE-TEST-01", "MR-FIX-LIVE-TEST-01"]]
        rep = evaluate_16tab_parity(HUB_ROOT, live_sheet_tabs={"Forensic_Bugs_Tracker": live_fbt})
        fbt_rep = next(t for t in rep["tabs"] if t["tab_id"] == "forensic_bugs_tracker")
        self.assertEqual(fbt_rep["delta"], 0)


if __name__ == "__main__":
    unittest.main()
