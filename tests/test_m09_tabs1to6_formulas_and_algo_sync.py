"""M09 Regression Suite — Tabs 1, 3, 4, 5, 6 In-Place Dynamic Formulas, P0 Calibration & 96-Algo Parity (<= 115 LOC)."""
from __future__ import annotations
import json, sys, unittest
from pathlib import Path

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.bot1002_parity_engine import evaluate_16tab_parity  # noqa: E402
from sheets_compiler.core_algorithms_stage1 import algo_optimization_focus_formula, verify_tab13_online_parity  # noqa: E402
from sheets_compiler.dashboard_charts import SEALED_CONSTANT_FROZENSET  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402
from sheets_compiler.workbook_tab_formulas import apply_grid_formulas  # noqa: E402


class TestM09Tabs1To6FormulasAndAlgoSync(unittest.TestCase):
    def test_tabs1_3_4_5_6_inplace_formulas_no_shadow_columns_and_rejected_guards(self):
        contract = {t["tab_id"]: t for t in json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))["tabs"]}
        self.assertEqual(len(contract), 17)
        self.assertEqual(len(contract["discussions_queue"]["headers"]), 22)
        self.assertEqual(len(contract["repo_registry"]["headers"]), 11)

        dash = {str(r[0]): r for r in json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))["rows"] if r}
        self.assertEqual(dash["total_repositories"][1], "=IFERROR(Repo_Registry!B2,0)")
        self.assertEqual(dash["org_net_total_xp"][1], "=IFERROR(Contributors_Master!Q2,0)")
        self.assertIn("Contributors_Master!B2", dash["multi_source_control_plane"][1])
        self.assertIn("Master_Task_Backlog!E2", dash["master_backlog_tracked_items"][1])
        self.assertIn('$H$1="🇮🇷 IR"', dash["total_repositories"][2])

        ipb = json.loads((HUB_ROOT / "ledger/sheets/inquiry_prompt_bench.json").read_text(encoding="utf-8"))["rows"]
        self.assertTrue(all(str(ipb[0][c]).startswith("=IFERROR(") for c in (1, 3, 5)))
        self.assertIn("Remediation_Waves!C2", ipb[0][5])
        self.assertTrue(str(ipb[3][1]).startswith('=IF(A4="","",IF(G4="CONFIRMED"'))
        self.assertTrue("DAO_Net=" in str(ipb[3][5]) and "EF_Fail=" in str(ipb[3][5]))

        dpv = json.loads((HUB_ROOT / "ledger/sheets/dao_prompt_votes.json").read_text(encoding="utf-8"))["rows"]
        self.assertIn('Veto="&COUNTIF(K3:K200,"VETO")&" | Net="&SUM(L3:L200)', str(dpv[0][10]))
        for r in dpv[1:]:
            self.assertTrue(str(r[3]).startswith("=IFERROR(INDEX(FILTER(Discussions_Queue!G$3:G$1000"))
            self.assertFalse(any(str(r[c]).startswith("=") for c in (7, 8, 9)))

        dq = json.loads((HUB_ROOT / "ledger/sheets/discussions_queue.json").read_text(encoding="utf-8"))["rows"]
        self.assertIn("Unreg:", str(dq[0][3]))
        self.assertTrue(any(r[5] == "TRIAGE_QUARANTINE_REVIEW" for r in dq[1:]))
        self.assertTrue(all(str(r[9]).startswith("=IFERROR(LET(") and "SPLIT" not in str(r[9]) for r in dq[1:]))

        rr = json.loads((HUB_ROOT / "ledger/sheets/repo_registry.json").read_text(encoding="utf-8"))["rows"]
        self.assertIn("AUTO-001", str(rr[0][7]))
        self.assertTrue(all(r[7] == f'=IF(C{i}="","",$H$2)' for i, r in enumerate(rr[1:], 3)))
        self.assertTrue(all("Issues_Queue!AF$3:AF$1000" in str(r[8]) and "Repo_Readmes_Master!G$3:G$200" in str(r[9]) for r in rr[1:]))

    def test_idempotency_tab13_calibrated_focus_and_bot1002_parity(self):
        for tid in ("dao_prompt_votes", "repo_registry", "discussions_queue"):
            spec = next(t for t in json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))["tabs"] if t["tab_id"] == tid)
            doc = json.loads((HUB_ROOT / spec["data_path"]).read_text(encoding="utf-8"))
            once = compute_tab_matrix(spec, doc, [], [])
            twice = apply_grid_formulas(tid, [list(r) for r in once])
            self.assertEqual(once, twice, f"Non-idempotent apply_grid_formulas on {tid}")
            for f in (c for r in twice for c in r if isinstance(c, str) and c.startswith("=")):
                self.assertIn(f, SEALED_CONSTANT_FROZENSET)
        self.assertIn("comp_w", algo_optimization_focus_formula(3))
        self.assertIn("w_load>=50000", algo_optimization_focus_formula(3))
        ok, drifts = verify_tab13_online_parity(HUB_ROOT)
        self.assertTrue(ok and drifts == 0)
        rep = evaluate_16tab_parity(HUB_ROOT)
        self.assertTrue(rep["ok"] and rep["verdict"] == "VERIFIED_FRESH (17/17)")


if __name__ == "__main__":
    unittest.main()
