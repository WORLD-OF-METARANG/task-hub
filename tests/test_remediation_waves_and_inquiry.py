"""Unit & Regression Tests for 12-Tab Decentralized Waves, Inquiry_Prompt_Bench & Title-Resolved Sync (<= 120 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.dashboard_charts import build_dashboard_visual_requests  # noqa: E402
from sheets_compiler.inquiry_prompt_tab import FORMULA_B16, FORMULA_D1, FORMULA_F1, FORMULA_H1  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402
from sheets_compiler.remediation_waves_sync import allocate_next_sheet_id, ensure_twelve_tabs_and_order, sync_inquiry_prompt_bench_tab, sync_remediation_waves_tab  # noqa: E402
from sheets_compiler.remediation_waves_tab import WAVES_HEADERS  # noqa: E402
from sheets_compiler.wave_signal_reconciler import is_dna_v210  # noqa: E402


class TestRemediationWavesAndInquiry(unittest.TestCase):
    def test_dna_210_signal_partition_and_uncluttered_dashboard_chart_bounds(self):
        self.assertTrue(is_dna_v210({"dna_schema_version": "2.1.0"}))
        self.assertTrue(is_dna_v210({"schema_version": "2.1.0"}))
        self.assertFalse(is_dna_v210({"schema_version": "2.0.0"}))

        sig = json.loads((HUB_ROOT / "ledger/live_governance_signals.json").read_text(encoding="utf-8"))
        self.assertIn("repo_topological_order", sig)
        self.assertGreaterEqual(len(sig["repo_topological_order"]), 41)
        rw = json.loads((HUB_ROOT / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8"))
        self.assertEqual(rw["headers"], WAVES_HEADERS)
        self.assertEqual(len(rw["headers"]), 18)
        total_in_waves = sum(len([x for x in str(r[5]).split(",") if x.strip()]) for r in rw["rows"])
        self.assertEqual(total_in_waves, sig["total_open_signals_scored"])
        self.assertIn("web-nextjs", {r[4] for r in rw["rows"]})
        w1 = [r for r in rw["rows"] if r[0] == "WAVE-01"]
        self.assertEqual([r[1] for r in w1], ["1/3", "2/3", "3/3"])
        self.assertEqual({r[4] for r in w1}, {"core-microservices", "faqhub-api", "sso-core"})
        self.assertTrue(all(r[15] is False for r in rw["rows"]))

        dash = json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))
        keys = [r[0] for r in dash["rows"]]
        self.assertNotIn("CRITICAL_REMEDIATION_WAVES", keys)
        self.assertIn("total_open_signals_scored", keys)
        matrix = compute_tab_matrix({"strategy": "TWO_TIER_DASHBOARD_V3"}, dash, [], [])
        t2_row = next(i for i, r in enumerate(matrix) if r[0] == "TIER_2_STATISTICAL_FEEDERS_START")
        reqs = build_dashboard_visual_requests(1001, matrix, {
            "charts": [{"chartId": c} for c in range(1001, 1007)],
            "rowGroups": [{"range": {"sheetId": 1001, "dimension": "ROWS", "startIndex": 50, "endIndex": 90}, "depth": 2}],
        })
        del_grps = [r for r in reqs if "deleteDimensionGroup" in r]
        self.assertEqual(len(del_grps), 2)
        pos_reqs = [r["updateEmbeddedObjectPosition"] for r in reqs if "updateEmbeddedObjectPosition" in r]
        self.assertEqual(len(pos_reqs), 6)
        self.assertTrue(all(p["fields"] == "*" for p in pos_reqs))
        max_anchor = max(p["newPosition"]["overlayPosition"]["anchorCell"]["rowIndex"] for p in pos_reqs)
        self.assertLessEqual(max_anchor + 7, t2_row)

    def test_inquiry_prompt_bench_layout_formulas_and_title_resolved_sync(self):
        ipb = json.loads((HUB_ROOT / "ledger/sheets/inquiry_prompt_bench.json").read_text(encoding="utf-8"))
        rows = ipb["rows"]
        self.assertEqual(len(rows), 17)
        self.assertEqual(rows[0][0], "ACTIVE_TARGET_WAVE")
        self.assertEqual(rows[2][0], "QUESTION_ID")
        self.assertEqual([rows[i][0] for i in range(3, 13)], [f"Q-{n:02d}" for n in range(1, 11)])
        self.assertEqual(rows[14][0], "GENERATED_EXECUTION_PROMPT_BELOW_INQUIRY")
        self.assertEqual(rows[15][0], "LIVE_SYNTHESIZED_PROMPT")
        self.assertEqual(rows[16][0], "BASELINE_WAVE01_PROMPT")
        for f in (FORMULA_D1, FORMULA_F1, FORMULA_H1, FORMULA_B16):
            self.assertTrue(f.startswith("="))
            self.assertEqual(f.count("("), f.count(")"))

        used = {0, 1001, 1002, 1003, 1005, 1804485187}
        self.assertEqual(allocate_next_sheet_id(used), 1011)
        self.assertEqual(allocate_next_sheet_id(used), 1012)

        contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
        live_sheets = {t["sheet_name"]: {"properties": {"sheetId": 1001 + i}} for i, t in enumerate(contract["tabs"]) if t["tab_id"] not in ("remediation_waves", "inquiry_prompt_bench")}
        calls = []
        def fake_req(method, _sid, suffix, _tok, body=None):
            calls.append((method, suffix, body))
            uq = sys.modules["urllib.parse"].unquote(suffix)
            if "Remediation_Waves!A2:R200" in uq:
                return 200, {"values": [["WAVE-01", "1/3", 63, "SCI-05", "sso-core", "F1", "U1", "MERGED", "VERIFIED", "ok", "5/5", "5/5", "https://github.com/WORLD-OF-METARANG/sso-core/pull/9", "a" * 40, "MERGED", "TRUE", "MERGED @ 2026-12-26T00:00:00Z", "2026"]]}
            if "Inquiry_Prompt_Bench!A1:H18" in uq:
                fake_live = [[""] * 8 for _ in range(17)]
                fake_live[0][1] = "WAVE-02"
                fake_live[3][6], fake_live[3][7] = "CONFIRMED", "- keep strict LF"
                return 200, {"values": fake_live}
            return 200, {}

        created = ensure_twelve_tabs_and_order("sheet-mock", "tok-mock", contract, live_sheets, ["a@b.c", "sa@b.c"], req_fn=fake_req)
        self.assertEqual(created, {"Remediation_Waves", "Inquiry_Prompt_Bench"})
        self.assertEqual(sync_remediation_waves_tab("sheet-mock", 1011, "tok-mock", json.loads((HUB_ROOT / "ledger/sheets/remediation_waves.json").read_text()), req_fn=fake_req), 200)
        self.assertEqual(sync_inquiry_prompt_bench_tab("sheet-mock", 1012, "tok-mock", ipb, ["WAVE-01", "WAVE-02"], [], req_fn=fake_req), 200)
        raw_puts = [c for c in calls if c[0] == "PUT" and "valueInputOption=RAW" in c[1]]
        self.assertEqual(len(raw_puts), 2)
        sso_row = next(r for r in raw_puts[0][2]["values"][1:] if r[4] == "sso-core")
        self.assertEqual(sso_row[14], "MERGED")
        self.assertIs(sso_row[15], False)
        self.assertEqual(raw_puts[1][2]["values"][0][1], "WAVE-02")
        self.assertEqual(raw_puts[1][2]["values"][3][6], "CONFIRMED")
        self.assertEqual(raw_puts[1][2]["values"][3][7], "- keep strict LF")
        user_batches = [c for c in calls if c[0] == "POST" and c[1] == "/values:batchUpdate"]
        self.assertEqual(len(user_batches), 1)
        self.assertEqual(len(user_batches[0][2]["data"]), 4)

    def test_isolated_tmp_12tab_check_without_siblings(self):
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "isolated" / "task-hub"
            for sub in ("schema", "scripts", "ledger"):
                shutil.copytree(HUB_ROOT / sub, iso / sub)
            p = subprocess.run([sys.executable, "-B", "scripts/compile_sheets_manifest.py", "--check", "--offline"], cwd=iso, capture_output=True, text=True, check=False)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("12 tabs verified", p.stdout)


if __name__ == "__main__":
    unittest.main()
