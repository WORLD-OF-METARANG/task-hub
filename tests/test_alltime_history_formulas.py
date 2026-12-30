"""ALG-SH-46..52 All-Time (Historical + Live) formula locks for Tabs 1, 6, 10 & Tab-13 refs (MR-FEAT-CA-ALLTIME-HISTORY-ALGOS-01)."""
import json
import sys
import unittest
from pathlib import Path

HUB_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HUB_ROOT / "scripts"))
from sheets_compiler import alltime_history_formulas as ahf  # noqa: E402
from sheets_compiler.core_algorithms_stage1 import KNOWN_FORMULATEXT_REFS  # noqa: E402


def _rows(tab: str) -> list:
    d = json.loads((HUB_ROOT / "ledger/sheets" / f"{tab}.json").read_text(encoding="utf-8"))
    return ([d["headers"]] + d["rows"]) if "headers" in d else d["rows"]


class TestAllTimeHistoryFormulas(unittest.TestCase):
    def test_alltime_registered_completed_prs_and_tiers(self):
        f = ahf.ALLTIME_FORMULAS
        self.assertEqual(ahf.ALLTIME_ZA_KEYS, ("alltime_registered_tasks", "alltime_completed_tasks", "alltime_merged_prs", "alltime_verified_code_deliveries", "alltime_tier_distribution_l1_l4"))
        self.assertIn("COUNTUNIQUE(FILTER({Issues_Queue!A3:A1000;Master_Task_Backlog!B3:B500}", f["alltime_registered_tasks"])
        self.assertIn("Historical_Tasks_Catalog!B2", f["alltime_registered_tasks"])
        self.assertNotIn("1688", "".join(f.values()))
        self.assertIn('"NEW_DONE_VERIFIED"', f["alltime_completed_tasks"])
        self.assertIn('COUNTIF(Historical_Tasks_Catalog!G$3:G$2500,"*PR*")', f["alltime_merged_prs"])
        self.assertIn("DIRECT_PUSH_MAIN", f["alltime_verified_code_deliveries"])
        self.assertIn("LEFT(Historical_Tasks_Catalog!F3:F2500,2)", f["alltime_tier_distribution_l1_l4"])
        for v in f.values():
            self.assertEqual(v.count("("), v.count(")"))
            self.assertEqual(v.count('"') % 2, 0)

    def test_sci_feeder_repo_status_and_contributor_kpi(self):
        self.assertEqual(len(ahf.SCI_BRANCH_NAMES), 8)
        sci = ahf.sci_alltime_tasks_formula("SCI-03")
        self.assertEqual(sci, '=IFERROR(COUNTIF(Issues_Queue!AG$3:AG$1000,"blockchain-cryptography")+COUNTIF(Historical_Tasks_Catalog!C$3:C$2500,"blockchain-cryptography"),0)')
        self.assertEqual(ahf.sci_alltime_tasks_formula("SCI-99"), "=0")
        self.assertEqual(ahf.rr_hist_tasks_term(7), "ht,COUNTIF(Historical_Tasks_Catalog!B$3:B$2500,C7),")
        self.assertEqual(ahf.cm_kpi_alltime_formula(3, "AI-KPI"), '=IF(D3="","","AI-KPI | AllTimeTasks="&(G3+I3))')
        self.assertEqual(ahf.cm_kpi_label(ahf.cm_kpi_alltime_formula(9, "Hist-KPI")), "Hist-KPI")
        self.assertEqual(ahf.cm_kpi_label("garbage"), "Hist-KPI")
        sealed = ahf.alltime_sealed_formulas()
        self.assertTrue(set(ahf.ALLTIME_FORMULAS.values()).issubset(sealed))

    def test_compiled_ledgers_emit_alltime_cells_and_tab13_refs(self):
        dash = {str(r[0]): r for r in _rows("dashboard_summary") if r}
        for k in ahf.ALLTIME_ZA_KEYS:
            self.assertEqual(dash[k][1], ahf.ALLTIME_FORMULAS[k])
        rr = _rows("repo_registry")
        self.assertIn('" | HistTasks="&ht', str(rr[2][9]))
        cm = _rows("contributors_master")
        self.assertTrue(str(cm[2][9]).startswith('=IF(D3="","","') and "AllTimeTasks=" in str(cm[2][9]))
        for ref in ("Dashboard_Summary!B40", "Dashboard_Summary!B44", "Dashboard_Summary!H88", "Contributors_Master!J3", "Repo_Registry!J3"):
            self.assertIn(ref, KNOWN_FORMULATEXT_REFS)


if __name__ == "__main__":
    unittest.main()
