"""Visual Geometry, 16-Tab Data Quality, Auto-RCA Preflight & DAO Burn Parity Tests (<= 128 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler import apps_script_client as asc  # noqa: E402
from sheets_compiler.citizen_impact_crawler import compute_progressive_vote_impact  # noqa: E402
from sheets_compiler.dashboard_charts import build_dashboard_visual_requests  # noqa: E402
from sheets_compiler.dashboard_theme import DASH_COL_WIDTHS, ZONE_C_ROW_HEIGHT_PX  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402

STALE_FLEET_RE = re.compile(r"(?:\b(?:39|40)\s*(?:-|\s)?(?:repositor(?:y|ies)|repos?)\b|ALL-(?:39|40)-REPOS|\b\d+/(?:39|40)\b|(?:۳۹|۴۰|39|40)\s*(?:-|\u200c|\s)?مخزن(?:ی)?)", re.IGNORECASE)
TRAILING_DOT_NUM_RE = re.compile(r"^[\d,]+\.$")


class Test16TabVisualsAndDataQuality(unittest.TestCase):
    def test_loc_ceilings_strict_lf_and_sast_hygiene(self):
        caps = [
            (HUB_ROOT / "scripts/sheets_compiler/dashboard_theme.py", 125),
            (HUB_ROOT / "scripts/sheets_compiler/operational_tabs.py", 128),
            (HUB_ROOT / "scripts/sheets_compiler/auto_rca_preflight.py", 120),
            (HUB_ROOT / "scripts/sheets_compiler/dashboard_charts.py", 130),
            (HUB_ROOT / "scripts/compile_sheets_manifest.py", 132),
            (HUB_ROOT / "scripts/sheets_compiler/apps_script_client.py", 105),
            (HUB_ROOT / "scripts/sheets_compiler/citizen_impact_crawler.py", 122),
            (HUB_ROOT / "docs/tasks/MR-GOV-SHEETS-16TAB-AUTONOMOUS-DECK-01/README.md", 55),
            (Path(__file__).resolve(), 128),
        ]
        for fp, cap in caps:
            raw = fp.read_bytes()
            self.assertNotIn(b"\r", raw, f"CRLF forbidden in {fp.name}")
            txt = raw.decode("utf-8")
            self.assertLessEqual(len(txt.splitlines()), cap, f"{fp.name} > {cap} LOC")
            self.assertNotIn("urllib.request." + "urlopen", txt, f"Bandit B310 forbidden in {fp.name}")

    def test_invariant_1_and_2_show_all_charts_and_navy_teal_1540px_geometry(self):
        dash = json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))
        matrix = compute_tab_matrix({"strategy": "TWO_TIER_DASHBOARD_V3"}, dash, [], [])
        self.assertEqual(matrix[0], ["metric_key", "metric_value", "notes", "", "", "", "🌐 UI_LANG / زبان", "🌐 EN"])
        self.assertEqual((sum(DASH_COL_WIDTHS[:4]), sum(DASH_COL_WIDTHS[4:8]), sum(DASH_COL_WIDTHS), 7 * ZONE_C_ROW_HEIGHT_PX), (750, 790, 1540, 308))
        reqs = build_dashboard_visual_requests(1001, matrix, {"charts": [], "rowGroups": [], "conditionalFormats": []})
        sp_reqs = [r["updateSheetProperties"]["properties"]["gridProperties"] for r in reqs if "updateSheetProperties" in r]
        self.assertTrue(any(gp.get("hideGridlines") is True and gp.get("frozenRowCount") == 1 for gp in sp_reqs))
        unhide_idx = next(i for i, r in enumerate(reqs) if "updateDimensionProperties" in r and r["updateDimensionProperties"]["range"]["dimension"] == "ROWS" and r["updateDimensionProperties"]["properties"].get("hiddenByUser") is False)
        collapse_idx = next(i for i, r in enumerate(reqs) if "updateDimensionGroup" in r)
        self.assertLess(unhide_idx, collapse_idx)
        charts = [r["addChart"]["chart"] for r in reqs if "addChart" in r]
        self.assertEqual([c["chartId"] for c in charts], [1001, 1002, 1003, 1004, 1005, 1006])
        for ch in charts:
            self.assertEqual(ch["spec"].get("hiddenDimensionStrategy"), "SHOW_ALL")
            pos = ch["position"]["overlayPosition"]
            self.assertEqual((pos["widthPixels"], pos["heightPixels"], pos["offsetXPixels"], pos["offsetYPixels"]), (660, 272, 12, 10))
            self.assertTrue(pos["widthPixels"] < 750 and pos["heightPixels"] < 308)
            dom = ch["spec"]["basicChart"]["domains"][0]["domain"]["sourceRange"]["sources"][0]
            for r_i in range(dom["startRowIndex"] + 1, dom["endRowIndex"]):
                self.assertTrue(str(matrix[r_i][1]).startswith("="))

    def test_invariant_3_and_4_historical_authors_anchors_zero_stale_39_40_and_mergers(self):
        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        self.assertEqual((contract["contract_id"], len(contract["tabs"])), ("METARANG-MASTER-SHEET-16TAB-CONTRACT", 16))
        ht = [r for r in json.loads((HUB_ROOT / "ledger/sheets/historical_tasks_catalog.json").read_text(encoding="utf-8"))["rows"] if not str(r[0]).startswith("📊")]
        self.assertEqual((len(ht), sum(1 for r in ht if "unknown" in str(r[9]).lower()), sum(1 for r in ht if str(r[11]).strip() == f"Evolves-From: {r[0]}")), (1676, 0, 0))
        self.assertEqual(sum(1 for r in ht if r[11] == "GENESIS_ROOT"), len({r[1] for r in ht}))
        for tab in contract["tabs"]:
            for r in json.loads((HUB_ROOT / tab["data_path"]).read_text(encoding="utf-8"))["rows"]:
                for cell in r:
                    txt = str(cell)
                    self.assertIsNone(STALE_FLEET_RE.search(txt), f"Stale 39/40 in {tab['sheet_name']}: {txt[:80]}")
                    self.assertNotIn("Base — XP", txt)
                    self.assertIsNone(TRAILING_DOT_NUM_RE.match(txt.strip()))
        iq_spec = next(t for t in contract["tabs"] if t["tab_id"] == "issues_queue")
        iq_payload = json.loads((HUB_ROOT / iq_spec["data_path"]).read_text(encoding="utf-8"))
        live_32 = ["task_uid", "epic_uid", "depends_on", "handoff_artifact", "hub_status", "dispatch_status", "dispatch_at", "target_repo", "shared_repos", "domain", "tier", "tech_status", "b_level", "w_tech", "w_platform", "w_cross", "base_score", "skills_tags", "title", "arch_microdata_json", "body_markdown", "fanout_mode", "progress_ratio", "target_directory", "directory_rationale", "estimated_days", "sla_due", "assignee_github", "citizen_id", "hub_issue_url", "target_issue_url", "error_log"]
        merged_iq = compute_tab_matrix(iq_spec, iq_payload, [live_32, ["EP-ALN-00"] + [""] * 7 + ["ALL-39-REPOS"] + [""] * 13 + ["0/39"] + [""] * 9], [], active_repo_count=41)
        self.assertEqual((len(merged_iq[0]), merged_iq[2][8], str(merged_iq[2][22]).startswith("=")), (35, "ALL-41-REPOS", True))
        snap_spec = next(t for t in contract["tabs"] if t["tab_id"] == "org_audit_snapshots")
        snap_payload = json.loads((HUB_ROOT / snap_spec["data_path"]).read_text(encoding="utf-8"))
        legacy_snaps = [["snapshot_id", "audit_version", "executed_at_utc", "total_repos", "total_layer_checks", "org_mean_readiness_pct", "critical_high_defects", "medium_low_enhancements", "readme_7lang_synced_repos", "k6_perf_module_status", "report_json_url", "notes"], ["SNAP-001", "AUDIT-v2026.12.18-R1", "2026-12-18T18:00:00Z", "39", "312", "82.3%", "7", "135", "0/40 (Queued in audit-engine)", "READY", "url1", "across 40 repos x 10 layers (400 checks)"], ["SNAP-002", "AUDIT-v2026.12.19-R2", "2026-12-19T09:47:00Z", "40", "408", "87.1%", "0", "128", "1/40 (EP-README-SYNC-00 ready)", "READY", "url2", "R2"], ["SNAP-003", "AUDIT-v2026.12.19-R3", "2026-12-27T08:00:32Z", "41", "418", "89.6%", "100%", "94.1%", "41/41", "41/41", "PASS", "R3"]]
        merged_snaps = compute_tab_matrix(snap_spec, snap_payload, legacy_snaps, [], active_repo_count=41)
        self.assertEqual(([r[0] for r in merged_snaps[2:]], str(merged_snaps[5][3]).startswith("=")), (["SNAP-001", "SNAP-002", "SNAP-003", "SNAP-004"], True))

    def test_invariant_5_burn_parity_gas_epoch_auto_rca_and_isolated_tmp_16tab(self):
        self.assertEqual(compute_progressive_vote_impact(16369, voter_level=13, target_level=4), {"effective_vote": 236.9586, "burned_amount": 12577.6622})
        captured_body: dict[str, str] = {}
        with mock.patch.object(asc, "google_https_json", side_effect=lambda h, m, p, hd, body=None, timeout=25: (captured_body.setdefault("b", body.decode("utf-8")) and (200, {"entries": []}))):
            asc.fetch_gas_error_incidents("proj-1", "tok-1")
        self.assertIn('timestamp>="2026-12-27T08:05:00Z"', json.loads(captured_body["b"])["filter"])
        rw = [r for r in json.loads((HUB_ROOT / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8"))["rows"] if not str(r[0]).startswith("📊")]
        self.assertTrue(all("BOT-1001=gsc-daily-intake-and-bot1001.yml:bot1001_dispatch" in str(r[9]) for r in rw))
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "iso_org" / "task-hub"
            for sub in ("schema", "scripts", "ledger"):
                shutil.copytree(HUB_ROOT / sub, iso / sub)
            p = subprocess.run([sys.executable, "-B", "scripts/compile_sheets_manifest.py", "--check", "--offline"], cwd=iso, capture_output=True, text=True, check=False)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("16 tabs verified", p.stdout)
        dash_doc = json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(len(dash_doc["rows"]) + 1, 137)
        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        dq_spec = next(t for t in contract["tabs"] if t["tab_id"] == "discussions_queue")
        dq_live = [dq_spec["headers"], ["D-1"] + [""] * 15 + ["39-repository mesh | ۳۹ مخزنی"] * 5 + ["QUEUED"]]
        dq_merged = compute_tab_matrix(dq_spec, {"headers": dq_spec["headers"], "rows": [["D-1"] + [""] * 21]}, dq_live, [], active_repo_count=41)
        self.assertEqual(dq_merged[2][16], "41-repository mesh | ۴۱ مخزنی")
        import push_master_sheet_gcp as pms
        calls: list[dict] = []
        with mock.patch.object(pms, "sheets_api_request", side_effect=lambda m, sid, suf, tok, body=None: (calls.append(body) or (200, {}))):
            pms._unlock_protections_for_sa("sid1", "own_tok", "own@x.io", "sa@x.io", {"Template_Schema": {"protectedRanges": [{"protectedRangeId": 77, "editors": {"users": ["own@x.io"]}}]}})
        self.assertEqual(calls[0]["requests"][0]["updateProtectedRange"]["protectedRange"]["editors"]["users"], ["own@x.io", "sa@x.io"])


if __name__ == "__main__":
    unittest.main()
