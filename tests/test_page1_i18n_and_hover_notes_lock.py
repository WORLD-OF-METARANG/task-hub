"""7-Invariant Regression & Non-Interference Lock Suite for Page-1 Sticky IR/EN Capsule & Hover Notes (<= 126 LOC)."""
from __future__ import annotations

import hashlib, json, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import push_master_sheet_gcp as pmsg  # noqa: E402
import sheets_compiler.dashboard_charts as dc  # noqa: E402
import sheets_compiler.page1_hover_and_i18n as p1  # noqa: E402
from sheets_compiler.dashboard_charts import CHART_DEFS, SEALED_FORMULAS, build_dashboard_visual_requests, sanitize_sheet_cell  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402

NOTE_HEADERS_6 = ("📘 عنوان کامل:", "💡 توضیح ساده (ویژه دانشجو و مشارکت‌کننده):", "🧪 مثال خوانش:", "🔹 مبدأ داده (Repo / API / Ledger):", "🔹 مسیر اتوماسیون و اسکریپت:", "🔹 فرمول محاسبه و اثر داوری:")
CROSS_REF_RE = re.compile(r"[A-Za-z_]+![A-Z$]+\d+:[A-Z$]+\d+|\b[ABDEG]\d+\b")


class TestPage1I18nAndHoverNotesLock(unittest.TestCase):
    def test_loc_caps_strict_lf_and_invariant_1_tabs_2_to_16_isolation(self):
        caps = [
            ("scripts/sheets_compiler/page1_hover_and_i18n.py", 124), ("scripts/sheets_compiler/dashboard_charts.py", 115),
            ("scripts/sheets_compiler/dashboard_formulas.py", 130), ("scripts/sheets_compiler/matrix_merger.py", 200),
            ("scripts/push_master_sheet_gcp.py", 265), ("scripts/compile_sheets_manifest.py", 132),
            ("tests/test_telemetry_v3_and_hb02_wakeup.py", 135), ("tests/test_page1_i18n_and_hover_notes_lock.py", 126),
        ]
        for rel, cap in caps:
            raw = (HUB_ROOT / rel).read_bytes()
            self.assertNotIn(b"\r", raw, f"CRLF in {rel}")
            self.assertLessEqual(len(raw.decode("utf-8").splitlines()), cap, f"{rel} > {cap}")
        self.assertNotIn(b"\r", (HUB_ROOT / "schema/page1-hover-notes-and-i18n.json").read_bytes())
        manifest = json.loads((HUB_ROOT / "ledger/sheets/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["tab_count"], 17)
        for t in manifest["tabs"]:
            if t["tab_id"] != "dashboard_summary":
                self.assertEqual(json.loads((HUB_ROOT / t["data_path"]).read_text(encoding="utf-8"))["sha256"], t["sha256"], t["tab_id"])
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "iso" / "task-hub"
            for sub in ("schema", "scripts", "ledger"):
                shutil.copytree(HUB_ROOT / sub, iso / sub)
            before_2_16 = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (iso / "ledger/sheets").glob("*.json") if p.name not in ("dashboard_summary.json", "manifest.json")}
            chk = subprocess.run([sys.executable, "-B", "scripts/compile_sheets_manifest.py", "--check", "--offline"], cwd=iso, capture_output=True, text=True, check=False)
            self.assertEqual(chk.returncode, 0, chk.stderr)
            self.assertIn("17 tabs verified", chk.stdout)
            after_2_16 = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (iso / "ledger/sheets").glob("*.json") if p.name not in ("dashboard_summary.json", "manifest.json")}
            self.assertEqual(before_2_16, after_2_16)

    def test_invariants_2_and_3_sealed_bilingual_formulas_and_chart_series_integrity(self):
        self.assertTrue("re" not in dc.__dict__ and "re" not in p1.__dict__)
        for bad in ('=IMPORTXML("https://evil.example","//a")', '=WEBSERVICE("https://evil.example")', "+500 XP"):
            self.assertTrue(str(sanitize_sheet_cell(bad)).startswith("'"))
        dash = json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))
        matrix = compute_tab_matrix({"strategy": "TWO_TIER_DASHBOARD_V3"}, dash, [], [])
        bilingual_count = 0
        for grid in (dash["rows"], matrix[1:]):
            for r in grid:
                for c in r:
                    if isinstance(c, str) and c.startswith('=IF($H$1="🇮🇷 IR",'):
                        bilingual_count += 1
                        self.assertIn(c, SEALED_FORMULAS)
                        self.assertEqual((sanitize_sheet_cell(c), c.count("("), c.count('"') % 2), (c, c.count(")"), 0))
                        body = c[len('=IF($H$1="🇮🇷 IR",') : -1]
                        split_i = next(i for i in range(len(body)) if body[i] == "," and body[:i].count("(") == body[:i].count(")") and body[:i].count('"') % 2 == 0)
                        self.assertEqual(set(CROSS_REF_RE.findall(body[:split_i])), set(CROSS_REF_RE.findall(body[split_i + 1 :])), c)
        self.assertGreaterEqual(bilingual_count, 120)
        idx_map = {str(r[0]): i for i, r in enumerate(matrix) if r and str(r[0])}
        reqs = build_dashboard_visual_requests(1001, matrix, {"charts": [], "rowGroups": [], "conditionalFormats": []})
        charts = [r["addChart"]["chart"] for r in reqs if "addChart" in r]
        self.assertEqual([c["chartId"] for c in charts], [1001, 1002, 1003, 1004, 1005, 1006])
        f_bounds = sorted(idx_map[t] for _, t, *_ in CHART_DEFS) + [len(matrix)]
        for ch, (_, tag, *_, cols) in zip(charts, CHART_DEFS):
            self.assertEqual(ch["spec"]["hiddenDimensionStrategy"], "SHOW_ALL")
            sr, er = idx_map[tag] + 1, next(x for x in f_bounds if x > idx_map[tag])
            for r_i in range(sr + 1, er):
                for ci, _ in cols:
                    cell_f = str(matrix[r_i][ci])
                    self.assertTrue(cell_f.startswith("=") and "$H$1" not in cell_f, f"{tag} r={r_i} c={ci}: {cell_f}")

    def test_invariants_4_5_6_and_7_gas_capsule_hover_notes_unlock_and_dry_run(self):
        dash = json.loads((HUB_ROOT / "ledger/sheets/dashboard_summary.json").read_text(encoding="utf-8"))
        m_default = compute_tab_matrix({"strategy": "TWO_TIER_DASHBOARD_V3"}, dash, [], [])
        self.assertEqual(m_default[0], ["metric_key", "metric_value", "notes", "", "", "", "🌐 UI_LANG / زبان", "🌐 EN"])
        m_ir = compute_tab_matrix({"strategy": "TWO_TIER_DASHBOARD_V3"}, dash, [["metric_key", "metric_value", "notes", "", "", "", "🌐 UI_LANG / زبان", "🇮🇷 IR"]], [])
        self.assertEqual(m_ir[0][7], "🇮🇷 IR")
        col_a = {str(r[0]) for r in m_ir if r and str(r[0])}
        for req_k in ("total_repositories", "forensic_incident_lessons_logged", "dao_had_e_tasar_net_units", "KPI_GPI", "KPI_BRANCH_PARITY", "SCI-01", "SCI-08", "FEEDER_ZSCORE_CONTROL"):
            self.assertIn(req_k, col_a)
        sim = subprocess.run(["node", "--test", "worker/test/sheets-modules-simulator.test.mjs"], cwd=HUB_ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(sim.returncode, 0, sim.stdout + sim.stderr)
        sheet_meta = {"properties": {"gridProperties": {"rowCount": 260, "columnCount": 26}}, "protectedRanges": [{"protectedRangeId": 55, "range": {"sheetId": 1001}, "unprotectedRanges": []}], "charts": []}
        reqs = build_dashboard_visual_requests(1001, m_ir, sheet_meta)
        dvs = [r["setDataValidation"] for r in reqs if "setDataValidation" in r]
        self.assertEqual((len(dvs), dvs[0]["range"], [v["userEnteredValue"] for v in dvs[0]["rule"]["condition"]["values"]], dvs[0]["rule"]["strict"], dvs[0]["rule"]["showCustomUi"]), (1, {"sheetId": 1001, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 7, "endColumnIndex": 8}, ["🇮🇷 IR", "🌐 EN"], True, True))
        note_reqs = [r["repeatCell"] for r in reqs if "repeatCell" in r and "note" in r["repeatCell"]["fields"]]
        self.assertTrue(all(nr["fields"] == "note" for nr in note_reqs))
        self.assertEqual((note_reqs[0]["range"], note_reqs[0]["cell"]), ({"sheetId": 1001, "startRowIndex": 0, "endRowIndex": 145, "startColumnIndex": 0, "endColumnIndex": 8}, {"note": ""}))
        self.assertGreaterEqual(len(note_reqs) - 1, 120)
        for nr in note_reqs[1:]:
            rng, lines = nr["range"], str(nr["cell"]["note"]).splitlines()
            self.assertTrue(0 <= rng["startRowIndex"] < rng["endRowIndex"] <= 260 and 0 <= rng["startColumnIndex"] < rng["endColumnIndex"] <= 8)
            self.assertTrue(len(lines) == 6 and all(ln.startswith(pfx) for ln, pfx in zip(lines, NOTE_HEADERS_6)))
        self.assertIn("protectedRanges(protectedRangeId,range,description,warningOnly,editors,unprotectedRanges)", pmsg.META_FIELDS_QUERY)
        h1_u = {"sheetId": 1001, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 7, "endColumnIndex": 8}
        self.assertEqual(p1.build_page1_h1_protection_requests(1001, sheet_meta), [{"updateProtectedRange": {"protectedRange": {"protectedRangeId": 55, "unprotectedRanges": [h1_u]}, "fields": "unprotectedRanges"}}])
        self.assertEqual(p1.build_page1_h1_protection_requests(1001, {"protectedRanges": [{"protectedRangeId": 55, "range": {"sheetId": 1001}, "unprotectedRanges": [h1_u]}]}), [])
        dry = subprocess.run([sys.executable, "-B", "scripts/push_master_sheet_gcp.py", "--dry-run"], cwd=HUB_ROOT, capture_output=True, text=True, check=False)
        self.assertEqual((dry.returncode, json.loads(dry.stdout)["ok"], json.loads(dry.stdout)["tab_count"]), (0, True, 17))


if __name__ == "__main__":
    unittest.main()
