"""Regression tests for INC-27 (PR #287 veto & q_exec schema guard) and GOV-WAVE-02 closure (<= 85 LOC)."""
from __future__ import annotations

import json
import math
from pathlib import Path
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
WAVE02_UIDS = (
    "MR-RCA-CORE-ALGORITHMS-4",
    "MR-BUG-GOV-ADMINLOCK-COREALGORI",
    "MR-FIX-COREAL-SEC-CA-01",
    "MR-FIX-COREAL-SEC-CA-02",
    "MR-BUG-CA-REGISTRY-FRESHNESS-COV-01",
    "MR-BUG-GOV-STD-CODEGRAPH",
    "MR-BUG-CG-LOCKFILE-ADVISORY-01",
    "MR-FIX-CODEGR-SEC-CG-01",
    "MR-FIX-CODEGR-SEC-CG-03",
    "MR-FIX-CODEGR-SEC-CG-04",
    "MR-FIX-CODEGR-SEC-CG-05",
    "MR-FIX-CODEGR-SEC-CG-06",
)


class TestInc27QExecGuardAndWave02Closure(unittest.TestCase):
    def test_inc27_logged_in_tab17_and_incident_lessons(self) -> None:
        ef = json.loads((REPO_ROOT / "ledger/execution-failures-ledger.json").read_text(encoding="utf-8"))
        records = ef.get("records") or []
        self.assertEqual(ef.get("total_records"), len(records))
        inc27_rows = [r for r in records if r.get("linked_guardrail_id") == "INC-27"]
        self.assertGreaterEqual(len(inc27_rows), 2)
        refs = {r.get("source_artifact_ref") for r in inc27_rows}
        self.assertIn("PR#287@6e4f22a0", refs)
        self.assertIn("WAVE02@q-exec-schema", refs)
        fil = json.loads((REPO_ROOT / "ledger/forensic-incident-lessons.json").read_text(encoding="utf-8"))
        self.assertIn("INC-27", {x.get("incident_id") for x in (fil.get("incidents") or [])})

    def test_verified_completions_q_exec_schema_and_12_wave02_awards(self) -> None:
        vc = json.loads((REPO_ROOT / "ledger/verified-completions.json").read_text(encoding="utf-8"))
        items = vc.get("completions") or []
        self.assertGreater(len(items), 0)
        hm_uids = {str(r.get("task_uid")) for r in items if r.get("citizen_id") == "HM-2000001"}
        for uid in WAVE02_UIDS:
            self.assertIn(uid, hm_uids, f"Missing HM-2000001 XP completion for {uid}")
        for rec in items:
            q_val = rec.get("q_exec")
            self.assertIsInstance(q_val, (int, float), f"Non-numeric q_exec in {rec.get('task_uid')}")
            self.assertTrue(math.isfinite(float(q_val)))
            self.assertGreaterEqual(float(q_val), 0.5)
            self.assertLessEqual(float(q_val), 2.0)

    def test_gov_wave02_closed_algos_65_covered_and_wave03_promoted(self) -> None:
        ws = json.loads((REPO_ROOT / "ledger/wave_execution_state.json").read_text(encoding="utf-8"))
        for slug in ("audit-engine", "core-algorithms", "code-graph"):
            self.assertEqual((ws.get("executions") or {}).get(slug, {}).get("status"), "MERGED")
        rw = json.loads((REPO_ROOT / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8"))["rows"]
        self.assertEqual((rw[1][0], rw[1][4]), ("GOV-WAVE-03", "multiverse-foundation"))
        self.assertEqual((rw[2][0], rw[2][4]), ("GOV-WAVE-03", "dao-governance"))
        self.assertTrue(str(rw[1][1]).startswith('=IF(A3="","",COUNTIF($A$3:A3,A3)') and str(rw[2][1]).startswith('=IF(A4="","",COUNTIF($A$3:A4,A4)'))
        self.assertTrue(str(rw[1][2]).startswith('=IF(E3="","",LET(') and str(rw[2][2]).startswith('=IF(E4="","",LET('))
        alg = json.loads((REPO_ROOT / "ledger/sheets/core_algorithms_registry.json").read_text(encoding="utf-8"))["rows"][1:]
        self.assertGreaterEqual(len(alg), 87)
        self.assertTrue(all("covered" in str(r[14]) for r in alg))


if __name__ == "__main__":
    unittest.main()
