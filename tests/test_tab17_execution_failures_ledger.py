"""Regression Lock Suite for Tab 17 Execution_Failures_Ledger & INC-25..26 (<= 100 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.dashboard_charts import SEALED_FORMULAS
from sheets_compiler.execution_failures_tab import build_execution_failures_rows, build_execution_failures_validation_requests
from sheets_compiler.failure_harvester import harvest_execution_failures, sanitize_zero_override_prose
from sheets_compiler.tab_top_monitors import MONITOR_TAG, is_monitor_row
from sheets_compiler.workbook_tab_formulas import WORKBOOK_SEALED_FORMULAS


class TestTab17ExecutionFailuresLedger(unittest.TestCase):
    def test_loc_caps_strict_lf_and_inc25_26_hygiene(self) -> None:
        for rel, cap in (
            ("scripts/sheets_compiler/failure_harvester.py", 124),
            ("scripts/sheets_compiler/execution_failures_tab.py", 120),
            ("scripts/sheets_compiler/wave_merge_backfill.py", 95),
            ("scripts/push_master_sheet_gcp.py", 288),
            ("tests/test_telemetry_v3_and_hb02_wakeup.py", 135),
            ("tests/test_tab17_execution_failures_ledger.py", 100),
        ):
            raw = (HUB_ROOT / rel).read_bytes()
            self.assertNotIn(b"\r", raw, rel)
            self.assertLessEqual(len(raw.decode("utf-8").splitlines()), cap, rel)
        self.assertNotIn("||" + " true", (HUB_ROOT / ".github/workflows/sync-master-google-sheet.yml").read_text(encoding="utf-8"))

    def test_tab17_contract_row2_monitor_backfill_and_page1_links(self) -> None:
        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        self.assertEqual(len(contract["tabs"]), 17)
        t17 = contract["tabs"][16]
        self.assertEqual((t17["tab_order"], t17["sheet_name"], t17["strategy"], t17["key_column"], len(t17["headers"])), (17, "Execution_Failures_Ledger", "APPEND_ONLY_BY_KEY", "failure_id", 18))
        harv = harvest_execution_failures(HUB_ROOT, allow_network=False, persist=False)
        refs = {r["source_artifact_ref"] for r in harv["records"]}
        for req_ref in ("RUN#52496692764", "RUN#52496947696", "RUN#52525609672", "PR#268@49c6e4b7", "PR#268@0b25136c", "PR#268@329480e9", "PR#285@2f1798e7", "PR#269/ISSUE#270"):
            self.assertIn(req_ref, refs)
        tab_doc = json.loads((HUB_ROOT / "ledger/sheets/execution_failures_ledger.json").read_text(encoding="utf-8"))
        self.assertTrue(is_monitor_row(tab_doc["rows"][0]))
        self.assertEqual(tab_doc["rows"][0][0], MONITOR_TAG)
        for cell in tab_doc["rows"][0][1:]:
            self.assertIn(cell, WORKBOOK_SEALED_FORMULAS)
        for r in tab_doc["rows"][1:]:
            self.assertIn(r[12], WORKBOOK_SEALED_FORMULAS)
            self.assertIn(r[14], WORKBOOK_SEALED_FORMULAS)
        dvs = build_execution_failures_validation_requests(1017, len(tab_doc["rows"]))
        self.assertTrue(all(x["setDataValidation"]["range"]["startRowIndex"] == 2 for x in dvs[1:]))
        dash = json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))
        d_map = {r[0]: r for r in dash["rows"] if len(r) >= 3}
        self.assertIn("Execution_Failures_Ledger!C2", d_map["bot1002_tab_monitors_parity"][1])
        self.assertIn("Execution_Failures_Ledger!O2", d_map["bot1002_periodic_runs_health"][1])
        for k in ("bot1002_tab_monitors_parity", "bot1002_periodic_runs_health"):
            self.assertIn(d_map[k][1], SEALED_FORMULAS)
            self.assertIn(d_map[k][2], SEALED_FORMULAS)
        self.assertEqual(sanitize_zero_override_prose("x #" + " no" + "sec y"), "x no-sec-token y")
        self.assertGreaterEqual(len(build_execution_failures_rows(harv)), 12)


if __name__ == "__main__":
    unittest.main()
