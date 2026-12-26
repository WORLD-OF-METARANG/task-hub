"""Regression tests for TELEMETRY_SCHEMA_V3, 6-Chart Sheets Specs, Isolated Determinism & HB-02 Wakeup (<= 135 LOC)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import automation_heartbeat_monitor as ahm  # noqa: E402
import compile_sheets_manifest as csm  # noqa: E402
from sheets_compiler.dashboard_charts import build_dashboard_visual_requests, sanitize_sheet_cell  # noqa: E402
from sheets_compiler.live_signals_collector import collect_live_governance_signals  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402
from sheets_compiler.probabilistic_engine import SCI_BRANCHES, run_probabilistic_telemetry  # noqa: E402

RTL_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")


class TestTelemetryV3AndHb02Wakeup(unittest.TestCase):
    def test_ae_mod_01_loc_strict_lf_and_zero_node_imports_in_worker(self):
        caps = [
            (HUB_ROOT / "scripts/sheets_compiler/live_signals_collector.py", 135),
            (HUB_ROOT / "scripts/sheets_compiler/probabilistic_engine.py", 135),
            (HUB_ROOT / "scripts/sheets_compiler/dashboard_charts.py", 135),
            (HUB_ROOT / "worker/src/heartbeat-auto-wakeup.js", 110),
            (HUB_ROOT / "worker/test/heartbeat-auto-wakeup.test.mjs", 90),
            (HUB_ROOT / "docs/tasks/MR-GOV-SHEETS-TELEMETRY-V3-01/README.md", 75),
            (Path(__file__).resolve(), 135),
        ]
        for fp, limit in caps:
            raw = fp.read_bytes()
            self.assertNotIn(b"\r", raw, f"CRLF forbidden in {fp.name}")
            self.assertLessEqual(len(raw.decode("utf-8").splitlines()), limit, f"{fp.name} exceeds {limit} LOC")
        worker_js = (HUB_ROOT / "worker/src/heartbeat-auto-wakeup.js").read_text(encoding="utf-8")
        self.assertNotIn("node:", worker_js)

    def test_en_only_telemetry_v3_criticality_waves_and_6_chart_specs(self):
        dash = json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(len(dash["rows"][0]), 8)
        for row in dash["rows"]:
            for cell in row:
                self.assertIsNone(RTL_RE.search(str(cell)), f"Non-EN script found in Dashboard_Summary: {cell}")

        by_key = {str(r[0]): r for r in dash["rows"] if r}
        self.assertEqual(by_key["telemetry_schema_version"][1], "TELEMETRY_SCHEMA_V3")
        self.assertEqual(by_key["random_seed_lock"][1], 20261226)
        for legacy_k in ("total_repositories", "verified_completions", "total_verified_xp", "total_tasks", "forensic_findings_total", "historical_tasks_total", "core_algorithms_total", "audit_version", "synced_at_utc"):
            self.assertIn(legacy_k, by_key)
        for code, _ in SCI_BRANCHES:
            self.assertIn(code, by_key)
        self.assertTrue(str(by_key["KPI_GPI"][6]).startswith("=SPARKLINE("))
        self.assertEqual(sanitize_sheet_cell("+500 XP"), "'+500 XP")
        self.assertEqual(sanitize_sheet_cell("=SPARKLINE(B10:G10)"), "=SPARKLINE(B10:G10)")

        reg = json.loads((HUB_ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
        tasks = json.loads((HUB_ROOT / "ledger/tasks-index.json").read_text(encoding="utf-8"))
        comp = json.loads((HUB_ROOT / "ledger/verified-completions.json").read_text(encoding="utf-8"))
        org_aud = json.loads((HUB_ROOT / "ledger/org-repo-audit-report.json").read_text(encoding="utf-8"))
        aud_sum = json.loads((HUB_ROOT / "ledger/audit-summary-latest.json").read_text(encoding="utf-8"))
        fbt = json.loads((HUB_ROOT / "ledger/sheets/forensic_bugs_tracker.json").read_text(encoding="utf-8"))["rows"]
        alg = json.loads((HUB_ROOT / "ledger/sheets/core_algorithms_registry.json").read_text(encoding="utf-8"))["rows"]
        hist = json.loads((HUB_ROOT / "ledger/sheets/historical_tasks_catalog.json").read_text(encoding="utf-8"))["rows"]
        hb = json.loads((HUB_ROOT / "schema/automation-heartbeats.json").read_text(encoding="utf-8"))
        sig = collect_live_governance_signals(HUB_ROOT, HUB_ROOT.parent, reg, fbt, tasks, hb, str(aud_sum["generated_at"]), check_only=True)
        tel = run_probabilistic_telemetry(sig, reg, tasks, comp, org_aud, aud_sum, alg, hist)
        self.assertGreater(len(tel["critical_issues_leaderboard"]), 50)
        for item in tel["critical_issues_leaderboard"]:
            self.assertGreaterEqual(item["criticality_score"], 0.0)
            self.assertLessEqual(item["criticality_score"], 100.0)
        self.assertGreaterEqual(len(tel["coupled_remediation_waves"]), 4)
        for w in tel["coupled_remediation_waves"]:
            self.assertIn(w["repo_count"], (2, 3), f"Wave {w['wave_id']} violated 2-3 repo cap: {w['repos']}")

        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        d_spec = {**next(t for t in contract["tabs"] if t["tab_id"] == "dashboard_summary"), "strategy": "TWO_TIER_DASHBOARD_V3"}
        matrix = compute_tab_matrix(d_spec, dash, [], [])
        add_reqs = build_dashboard_visual_requests(1001, matrix, {"charts": [], "rowGroups": [], "conditionalFormats": [{"x": 1}]})
        chart_adds = [r["addChart"]["chart"] for r in add_reqs if "addChart" in r]
        self.assertEqual([c["chartId"] for c in chart_adds], [1001, 1002, 1003, 1004, 1005, 1006])
        for ch in chart_adds:
            dom = ch["spec"]["basicChart"]["domains"][0]["domain"]["sourceRange"]["sources"][0]
            self.assertGreater(dom["startRowIndex"], 40)
            self.assertLessEqual(dom["endRowIndex"], len(matrix))
            self.assertGreaterEqual(dom["endRowIndex"] - dom["startRowIndex"], 5)
        upd_reqs = build_dashboard_visual_requests(1001, matrix, {"charts": [{"chartId": c} for c in range(1001, 1007)]})
        self.assertEqual([r["updateChartSpec"]["chartId"] for r in upd_reqs if "updateChartSpec" in r], [1001, 1002, 1003, 1004, 1005, 1006])
        grp_upds = [r["updateDimensionGroup"]["dimensionGroup"] for r in upd_reqs if "updateDimensionGroup" in r]
        self.assertEqual(len(grp_upds), 1)
        self.assertTrue(grp_upds[0]["collapsed"])

    def test_isolated_tmp_runner_check_without_siblings(self):
        committed_sha = json.loads((HUB_ROOT / "ledger/sheets/manifest.json").read_text(encoding="utf-8"))["manifest_sha256"]
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "isolated_org" / "task-hub"
            for sub in ("schema", "scripts", "ledger"):
                shutil.copytree(HUB_ROOT / sub, iso / sub)
            proc = subprocess.run([sys.executable, "-B", "scripts/compile_sheets_manifest.py", "--check", "--offline"], cwd=iso, capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("10 tabs verified", proc.stdout)
            iso_sha = json.loads((iso / "ledger/sheets/manifest.json").read_text(encoding="utf-8"))["manifest_sha256"]
            self.assertEqual(iso_sha, committed_sha)

    def test_hb02_wakeup_and_bale_alert_classification_separation(self):
        spec = json.loads((HUB_ROOT / "schema/automation-heartbeats.json").read_text(encoding="utf-8"))
        now = datetime(2026, 12, 26, 18, 0, tzinfo=timezone.utc)
        runs = {
            "task-hub/build-science-resume.yml": [{"status": "completed", "conclusion": "success", "updated_at": "2026-12-26T17:30:00Z"}],
            "task-hub/rca-comment-to-milestone.yml": [{"status": "completed", "conclusion": "success", "updated_at": "2026-12-26T14:30:00Z"}],
            "task-hub/sync-master-google-sheet.yml": [{"status": "completed", "conclusion": "success", "updated_at": "2026-12-26T17:20:00Z"}],
            "task-hub/sla-watchdog.yml": [{"status": "completed", "conclusion": "success", "updated_at": "2026-12-26T17:10:00Z"}],
            "audit-engine/cyclic-audit-loop.yml": [{"status": "completed", "conclusion": "success", "updated_at": "2026-12-26T17:00:00Z"}],
        }
        rep_stale = ahm.evaluate_heartbeats(spec, runs, now_dt=now)
        self.assertEqual(rep_stale["alert_classification"], "WORKFLOW_HEARTBEAT_DEGRADED")
        self.assertEqual(rep_stale["failed_tabs"], [])
        self.assertEqual(len(rep_stale["degraded_workflows"]), 1)
        self.assertTrue(ahm.dispatch_bale_alert(rep_stale)["sheets_health_suppressed"])
        dispatched = []
        woken = ahm.auto_wakeup_stale_heartbeats(spec, runs, token="tok", now_dt=now, dispatch_fn=lambda o, r, w, t, ref: dispatched.append(w) or True)
        self.assertEqual(woken, ["HB-02"])
        self.assertEqual(dispatched, ["rca-comment-to-milestone.yml"])
        self.assertTrue(ahm.evaluate_heartbeats(spec, runs, now_dt=now, woken_ids=set(woken))["ok"])


if __name__ == "__main__":
    unittest.main()
