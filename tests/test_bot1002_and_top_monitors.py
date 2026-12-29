"""Regression Lock Suite for #262..#266, INC-24 Wave Isolation, Row-2 Monitors & BOT-1002 (<= 126 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest
from unittest import mock
import urllib.parse

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import bot1002_sheet_inspector as b1002  # noqa: E402
from rca_engine.milestone_scheduler import schedule_rca_escalation  # noqa: E402
from sheets_compiler.bot1002_parity_engine import verify_wave_isolation_and_anti_stale  # noqa: E402
from sheets_compiler.dashboard_charts import SEALED_FORMULAS  # noqa: E402
from sheets_compiler.gcp_auth import build_validation_expansion_requests  # noqa: E402
from sheets_compiler.github_parity_backfill import run_github_parity_backfill  # noqa: E402
from sheets_compiler.governance_plane_auditor import has_enforced_main_ruleset  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402
from sheets_compiler.remediation_waves_sync import sync_remediation_waves_tab  # noqa: E402
from sheets_compiler.tab_top_monitors import MONITOR_TAG, TABULAR_MONITOR_SPECS, is_monitor_row  # noqa: E402
from sheets_compiler.wave_layer_policy import scrub_stale_merged_state  # noqa: E402


class TestBot1002AndTopMonitors(unittest.TestCase):
    def test_loc_caps_strict_lf_and_zero_urlopen(self) -> None:
        caps = [
            ("scripts/bot1002_sheet_inspector.py", 126),
            ("scripts/sheets_compiler/bot1002_parity_engine.py", 126),
            ("scripts/sheets_compiler/tab_top_monitors.py", 124),
            ("scripts/sheets_compiler/wave_layer_policy.py", 110),
            ("scripts/sheets_compiler/github_parity_backfill.py", 126),
            ("scripts/sheets_compiler/governance_plane_auditor.py", 124),
            ("tests/test_bot1002_and_top_monitors.py", 126),
            ("docs/tasks/MR-GOV-BOT1002-AND-16TAB-PARITY/README.md", 28),
        ]
        for rel, cap in caps:
            raw = (HUB_ROOT / rel).read_bytes()
            self.assertNotIn(b"\r", raw, f"CRLF forbidden in {rel}")
            txt = raw.decode("utf-8")
            self.assertLessEqual(len(txt.splitlines()), cap, f"{rel} > {cap} LOC")
            self.assertNotIn("urllib.request." + "urlopen", txt)

    def test_262_ruleset_adminlock_and_264_external_triage_quarantine(self) -> None:
        good_rs = [{"id": 77, "enforcement": "active", "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"]}}, "rules": [{"type": "pull_request"}, {"type": "required_status_checks"}], "bypass_actors": [{"actor_id": 6097802, "actor_type": "Integration"}]}]
        bad_rs = [{**good_rs[0], "bypass_actors": [{"actor_id": 5, "actor_type": "RepositoryRole"}]}]
        self.assertTrue(has_enforced_main_ruleset("tok", "task-hub", gh_get_fn=lambda _t, _p: (200, good_rs)))
        self.assertFalse(has_enforced_main_ruleset("tok", "task-hub", gh_get_fn=lambda _t, _p: (200, bad_rs)))
        posted: list[dict] = []
        def fake_gh(method, ep, _tok, payload=None):
            if method == "GET" and "milestones" in ep: return 200, [{"number": 1, "title": "GOV-RCA-12 P2 Remediation (168h SLA)", "due_on": "2027-01-05T00:00:00Z"}]
            if method == "GET" and "issues" in ep: return 200, []
            if method == "POST" and ep.endswith("/issues"):
                posted.append(payload); return 201, {"number": 255, "id": 99, "html_url": "https://github.com/WORLD-OF-METARANG/task-hub/issues/255"}
            return 200, {"html_url": "https://github.com/WORLD-OF-METARANG/token-psc/issues/36#issuecomment-1"}
        cand = {"rca_id": "RCA-EXT-1", "severity": "P2", "sla_hours": 168, "triggers": ["bug"], "reporter_profile": {"citizen_id": None, "claim_status": "unverified"}, "issue": {"repo": "token-psc", "number": 36, "author": "extuser", "title": "Ext report", "url": "https://github.com/WORLD-OF-METARANG/token-psc/issues/36", "author_association": "NONE"}}
        bp = {"task_uid": "MR-RCA-TOKEN-PSC-36", "reported_repo": "token-psc", "lockstep_group_uid": "LS-RCA-1", "execution_order_upstream_first": ["token-psc"], "upstream_candidates": [], "dokploy_stage_enabled_repos": [], "stage_first_plan": [{"milestone": "M1", "requirement": "Verify"}], "non_regression_guardrails": ["G1"], "boundary_decision": {"mode": "EXISTING_REPO", "new_repo_idea_rfc_needed": False, "rationale": "In scope"}}
        with mock.patch("rca_engine.milestone_scheduler.gh_request", side_effect=fake_gh):
            res = schedule_rca_escalation(cand, bp, {"records": {}}, token="t")
        self.assertIn("stage:triage", posted[0]["labels"])
        self.assertNotIn("stage:in-progress", posted[0]["labels"])
        self.assertEqual(res["quarantine_state"], "STAGE_TRIAGE_QUARANTINED")
        swf = (HUB_ROOT / ".github/workflows/sync-master-google-sheet.yml").read_text(encoding="utf-8")
        self.assertIn('push_master_sheet_gcp.py "${ARGS[@]}" | tee /tmp/gcp-sheets-sync-summary.json', swf)

    def test_263_backfill_265_inc24_row2_monitors_and_266_bot1002_parity(self) -> None:
        self.assertEqual(run_github_parity_backfill(HUB_ROOT, offline=True)["added_completions"], 0)
        incs = json.loads((HUB_ROOT / "ledger/forensic-incident-lessons.json").read_text(encoding="utf-8"))["incidents"]
        self.assertGreaterEqual(len(incs), 24)
        self.assertEqual(incs[-1]["incident_id"], "INC-26")
        self.assertEqual(scrub_stale_merged_state({"status": "MERGED", "merge_commit_sha": "abc"}, open_work=True), {})
        rw_doc = json.loads((HUB_ROOT / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8"))
        iso = verify_wave_isolation_and_anti_stale(HUB_ROOT, rw_doc["rows"])
        self.assertTrue(iso["ok"], iso["violations"])
        self.assertEqual(iso["active_waves"].get("GOV-WAVE-02"), ["audit-engine", "core-algorithms", "code-graph"])
        self.assertEqual(iso["active_waves"].get("WAVE-01"), ["core-microservices", "sso-core", "faqhub-api"])
        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        for t in contract["tabs"]:
            tid = t["tab_id"]
            rows = json.loads((HUB_ROOT / t["data_path"]).read_text(encoding="utf-8"))["rows"]
            if tid in TABULAR_MONITOR_SPECS:
                self.assertTrue(is_monitor_row(rows[0]), tid)
                for cell in rows[0]:
                    if isinstance(cell, str) and cell.startswith("="): self.assertIn(cell, SEALED_FORMULAS)
        iq_spec = next(t for t in contract["tabs"] if t["tab_id"] == "issues_queue")
        dvs = build_validation_expansion_requests(iq_spec, 1007, iq_spec["headers"], 50, ["WORLD-OF-METARANG/task-hub"])
        self.assertEqual(dvs[-1]["setDataValidation"]["range"]["startRowIndex"], 2)
        calls: list[tuple[str, str]] = []
        sync_remediation_waves_tab("sid", 1011, "tok", rw_doc, req_fn=lambda m, _s, u, _t, _b=None: calls.append((m, urllib.parse.unquote(u))) or (200, {}))
        self.assertTrue(any("Remediation_Waves!A2:R2?valueInputOption=USER_ENTERED" in u for _, u in calls))
        dash_rows = json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))["rows"]
        beta_hdr = dash_rows[[r[0] for r in dash_rows].index("FEEDER_BETA_POSTERIORS") + 1]
        self.assertEqual(beta_hdr[:3], ["beta_sci_branch", "posterior_mean", "ci95_low"])
        snap_m = compute_tab_matrix(next(t for t in contract["tabs"] if t["tab_id"] == "org_audit_snapshots"), json.loads((HUB_ROOT / "ledger/sheets/org_audit_snapshots.json").read_text(encoding="utf-8")), [], [])
        self.assertEqual(snap_m[1][0], MONITOR_TAG)
        self.assertNotIn("(INC_Guardrails=18/18", str(snap_m[-1][11]))
        bot_doc = json.loads((HUB_ROOT / "schema/bots/BOT-1002.json").read_text(encoding="utf-8"))
        self.assertEqual((bot_doc["bot_id"], bot_doc["app_id"], bot_doc["bot_login"], bot_doc["arbiter_rule_id"]), ("BOT-1002", 6447771, "world-of-metarang-bot-1002[bot]", "AE-SHEET-PARITY-05"))
        self.assertEqual((bot_doc["inspection_cadence_minutes"], bot_doc["freshness_sla_minutes"], bot_doc["installation_id"]), (30, 45, 198939110))
        rep = b1002.run_bot1002_inspection(offline=True, persist=False)
        self.assertEqual((rep["ok"], rep["verdict"], rep["inspector_actor"], rep["app_id"]), (True, "VERIFIED_FRESH (17/17)", "world-of-metarang-bot-1002[bot]", 6447771))
        seq = [{"ok": False, "max_abs_delta": 1, "formula_error_count": 0}, {"ok": True, "max_abs_delta": 0, "formula_error_count": 0, "verdict": "VERIFIED_FRESH (17/17)"}]
        with mock.patch("bot1002_sheet_inspector.evaluate_16tab_parity", side_effect=seq), mock.patch("bot1002_sheet_inspector._fetch_github_counts", return_value={"active_repos": len(json.loads((HUB_ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))["repositories"])}):
            r2 = b1002.run_bot1002_inspection(offline=False, auto_heal=False, persist=False, sleep_fn=lambda _s: None)
        self.assertTrue(r2.get("transient_concurrency_retried") and r2["ok"])


if __name__ == "__main__":
    unittest.main()
