"""Regression Lock Suite for 16-Tab Master Sheet 5-Bug Remediation (#245..#249 & INC-07..18; <= 124 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest
from unittest import mock

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import push_master_sheet_gcp as pmsg  # noqa: E402
from sheets_compiler.dashboard_charts import SEALED_CONSTANT_FROZENSET, build_dashboard_visual_requests  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402
from sheets_compiler.workbook_hover_notes import NOTE_PREFIXES_6, build_workbook_single_batch_ux_requests  # noqa: E402


from sheets_compiler.core_algorithms_stage1 import eval_wave_score_bound  # noqa: E402

class TestWorkbook16TabCompleteHardening(unittest.TestCase):
    def test_245_page1_dedup_bilingual_chart_subtitles_and_col_only_trim(self) -> None:
        dash = json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))
        keys = [str(r[0]) for r in dash["rows"] if r and str(r[0])]
        self.assertNotIn("repositories", keys)
        self.assertEqual(keys.count("total_repositories"), 1)
        m_en = compute_tab_matrix({"strategy": "TWO_TIER_DASHBOARD_V3"}, dash, [], [])
        m_ir = compute_tab_matrix({"strategy": "TWO_TIER_DASHBOARD_V3"}, dash, [["metric_key", "", "", "", "", "", "", "🇮🇷 IR"]], [])
        ch_en = [r["addChart"]["chart"]["spec"] for r in build_dashboard_visual_requests(1001, m_en, {"charts": []}) if "addChart" in r]
        ch_ir = [r["addChart"]["chart"]["spec"] for r in build_dashboard_visual_requests(1001, m_ir, {"charts": []}) if "addChart" in r]
        self.assertEqual(len(ch_en), 6)
        for en_s, ir_s in zip(ch_en, ch_ir):
            self.assertTrue(en_s["title"] and en_s["subtitle"] and en_s["title"] == ir_s["subtitle"] and en_s["subtitle"] == ir_s["title"])
            self.assertEqual(en_s["hiddenDimensionStrategy"], "SHOW_ALL")
            self.assertTrue(all(" / " in ax["title"] for ax in en_s["basicChart"]["axis"]))

    def test_246_issues_queue_35col_parity_formulas_and_ep_aln_00_reconcile(self) -> None:
        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        iq_spec = next(t for t in contract["tabs"] if t["tab_id"] == "issues_queue")
        iq_doc = json.loads((HUB_ROOT / iq_spec["data_path"]).read_text(encoding="utf-8"))
        self.assertEqual((len(iq_spec["headers"]), iq_doc["col_count"]), (35, 35))
        for r in [x for x in iq_doc["rows"] if not str(x[0]).startswith("📊")]:
            self.assertEqual(len(r), 35)
            self.assertIsInstance(r[12], int)
            self.assertTrue(str(r[16]).startswith("=IF(AND(ISNUMBER(M") and str(r[22]).startswith("=IF(LEN(A"))
        stale_aln = [iq_spec["headers"], ["EP-ALN-00", "EP-ALN-00", "", "", "DRAFT", "DRAFT", *[""] * 29]]
        merged = compute_tab_matrix(iq_spec, iq_doc, stale_aln, [], active_repo_count=41)
        aln_row = next(r for r in merged[1:] if r[0] == "EP-ALN-00")
        self.assertEqual((aln_row[4], aln_row[27]), ("IN_HUB", "hosseinqadiri")); self.assertIn('"HM-2000001"', str(aln_row[28]))

    def test_247_backlog_hydration_vault_buffer_and_automations_algorithms_freshness(self) -> None:
        bl = [x for x in json.loads((HUB_ROOT / "ledger/sheets/master_task_backlog.json").read_text(encoding="utf-8"))["rows"] if not str(x[0]).startswith("📊")]
        self.assertEqual(len(bl), 199)
        with_uid = [r for r in bl if str(r[1]).strip()]
        draft_buf = [r for r in bl if not str(r[1]).strip() and r[23] == "SHEET_DRAFT_VAULT"]
        self.assertGreaterEqual(len(with_uid), 185)
        self.assertEqual(len(draft_buf), 10)
        self.assertTrue(all(str(r[7]).startswith("=IF(") and str(r[12]).startswith("=IF(") and str(r[13]).startswith("=COUNTIF(") for r in with_uid) and all(str(r[27]).startswith("ZONE_") for r in with_uid if str(r[0]).startswith("IN-")))
        ar = json.loads((HUB_ROOT / "ledger/sheets/automations_registry.json").read_text(encoding="utf-8"))["rows"]
        auto1 = next(r for r in ar if r[0] == "AUTO-001")
        self.assertIn("41 callers (41x8-gate)", str(auto1[5]))
        self.assertEqual(auto1[13], "MR-BUG-GOV-V2DRIFT-CIACTIONS")
        self.assertFalse(any("MR-AUTO-FIX-" in str(r[13]) for r in ar))
        alg = [x for x in json.loads((HUB_ROOT / "ledger/sheets/core_algorithms_registry.json").read_text(encoding="utf-8"))["rows"] if not str(x[0]).startswith("📊")]
        self.assertTrue(all(str(r[-1]) >= "2026-12-22T21:35:10Z" for r in alg))

    def test_248_waves_88_to_99_5_calibration_hold_wave_gate_and_live_snap_kpis(self) -> None:
        rw = [x for x in json.loads((HUB_ROOT / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8"))["rows"] if not str(x[0]).startswith("📊")]
        gov_scores = [eval_wave_score_bound(r[0], r[2], r[5], r[7], r[14]) for r in rw if str(r[0]).startswith("GOV-WAVE-")]
        prod_scores = [eval_wave_score_bound(r[0], r[2], r[5], r[7], r[14]) for r in rw if str(r[0]).startswith("WAVE-")]
        self.assertTrue(gov_scores and all(isinstance(s, float) and 88.0 <= s <= 99.5 for s in gov_scores))
        self.assertTrue(prod_scores and max(prod_scores) < min(gov_scores))
        self.assertTrue(all("HELD_ON_INQUIRY_BENCH" in str(r[11]) and r[11] in SEALED_CONSTANT_FROZENSET for r in rw))
        ipb = json.loads((HUB_ROOT / "ledger/sheets/inquiry_prompt_bench.json").read_text(encoding="utf-8"))["rows"]
        self.assertIn("READY_DAO_FAST_TRACK", str(ipb[0][7]))
        self.assertIn('Dashboard_Summary!$H$1="🇮🇷 IR"', str(ipb[1][0]))
        snap = json.loads((HUB_ROOT / "ledger/sheets/org_audit_snapshots.json").read_text(encoding="utf-8"))["rows"][-1]
        self.assertTrue(str(snap[11]).startswith("=") and 'MATCH("KPI_GPI",Dashboard_Summary!' in str(snap[11]))

    def test_249_single_batch_16tab_hover_notes_template_schema_dv_and_inc10_col_trim(self) -> None:
        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        ipb = json.loads((HUB_ROOT / "ledger/sheets/inquiry_prompt_bench.json").read_text(encoding="utf-8"))["rows"]
        live = {t["sheet_name"]: {"properties": {"sheetId": 1000 + i, "gridProperties": {"rowCount": 260, "columnCount": 26 if i == 1 else len(t["headers"]) + 3}}} for i, t in enumerate(contract["tabs"], 1)}
        dims = {t["sheet_name"]: (40, 8 if t["tab_id"] == "dashboard_summary" else len(t["headers"])) for t in contract["tabs"]}
        reqs = build_workbook_single_batch_ux_requests(contract, live, dims, inquiry_rows=ipb)
        del_dims = [r["deleteDimension"]["range"] for r in reqs if "deleteDimension" in r]
        self.assertEqual(len(del_dims), 17)
        self.assertTrue(all(d["dimension"] == "COLUMNS" for d in del_dims))
        self.assertEqual((del_dims[0]["startIndex"], del_dims[0]["endIndex"]), (8, 26))
        upd_notes = [v["note"] for r in reqs if "updateCells" in r for row in r["updateCells"]["rows"] for v in row["values"] if v.get("note")]
        self.assertGreaterEqual(len(upd_notes), 260)
        for n in upd_notes:
            lines = n.splitlines()
            self.assertEqual(len(lines), 6)
            self.assertTrue(all(ln.startswith(pfx) for ln, pfx in zip(lines, NOTE_PREFIXES_6)))
        tpl_sid = live["Template_Schema"]["properties"]["sheetId"]
        tpl_dvs = [r["setDataValidation"] for r in reqs if "setDataValidation" in r and r["setDataValidation"]["range"]["sheetId"] == tpl_sid]
        self.assertEqual(tpl_dvs[0]["range"]["endRowIndex"], 2)
        self.assertNotIn("rule", tpl_dvs[0])
        self.assertTrue(all(d["range"]["startRowIndex"] == 2 and "rule" in d for d in tpl_dvs[1:]))
        live_8col = {**live, "Dashboard_Summary": {"properties": {"sheetId": 1001, "gridProperties": {"rowCount": 260, "columnCount": 8}}}}
        self.assertFalse(any(r.get("deleteDimension", {}).get("range", {}).get("sheetId") == 1001 for r in build_workbook_single_batch_ux_requests(contract, live_8col, dims, inquiry_rows=ipb)))
        self.assertIn("gridProperties(rowCount,columnCount", pmsg.META_FIELDS_QUERY)


if __name__ == "__main__":
    unittest.main()
