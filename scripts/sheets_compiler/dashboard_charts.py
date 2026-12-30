"""Two-Tier Dashboard_Summary Builder & Bilingual SHOW_ALL 6-Chart Sheets Specs (<= 115 LOC)."""
from __future__ import annotations

from typing import Any

from sheets_compiler.dashboard_feeder_formulas import build_dynamic_tier2_feeders, build_dynamic_zone_b_rows
from sheets_compiler.dashboard_formulas import SIBLING_FORMULAS, ZONE_A_NOTE_FORMULAS, build_zone_a_rows, build_zone_d_sci_rows, sealed_formula_set
from sheets_compiler.dashboard_theme import CHART_SERIES_PALETTE, NAVY, TEAL, WHITE, build_navy_teal_theme_requests
from sheets_compiler.inquiry_prompt_tab import INQUIRY_SEALED_FORMULAS
from sheets_compiler.page1_hover_and_i18n import ASCII_TO_UTF8_MAP, BANNER_BILINGUAL_SUBTITLES, LANG_IR, PAGE1_SEALED_FORMULAS, build_h1_capsule_and_hover_requests
from sheets_compiler.workbook_tab_formulas import WORKBOOK_SEALED_FORMULAS

DASH_COLS = 8
_SCI_CODES = [f"SCI-0{i}" for i in range(1, 9)]
_Z_METRICS = ["GPI", "CDR", "AOR", "TTFG", "BRI", "CCR", "DCR"]


def _precompute_sealed_formulas() -> frozenset[str]:
    rows: list[list[Any]] = []
    for t1_n in (32, 33, 34, 35, 38, 39, 43):
        zb_r0 = 3 + t1_n
        zd_r0 = zb_r0 + len(_Z_METRICS) + 2
        t2_r0 = zd_r0 + len(_SCI_CODES) + 22
        t2, rmap = build_dynamic_tier2_feeders(_SCI_CODES, zd_r0, t2_r0)
        zb = build_dynamic_zone_b_rows(_Z_METRICS, zb_r0, rmap["zscore"], rmap["fan"])
        zd = build_zone_d_sci_rows([[c, ""] for c in _SCI_CODES], zd_r0, rmap["beta"], rmap["entropy"])
        rows.extend(t2 + zb + zd)
    sparks = frozenset({"=SPARKLINE(B10:G10)"}) | frozenset(f"=SPARKLINE(B{r}:{c}{r2})" for r in range(40, 220) for c, r2 in (("G", r), ("B", r + 5)))
    return sealed_formula_set(rows) | frozenset(SIBLING_FORMULAS.values()) | frozenset(ZONE_A_NOTE_FORMULAS.values()) | PAGE1_SEALED_FORMULAS | frozenset(ASCII_TO_UTF8_MAP.keys()) | frozenset(ASCII_TO_UTF8_MAP.values()) | INQUIRY_SEALED_FORMULAS | WORKBOOK_SEALED_FORMULAS | sparks


SEALED_CONSTANT_FROZENSET: frozenset[str] = _precompute_sealed_formulas()
SEALED_FORMULAS: frozenset[str] = SEALED_CONSTANT_FROZENSET
_SEALED_FORMULAS: frozenset[str] = SEALED_CONSTANT_FROZENSET
CHART_DEFS: list[tuple[int, str, str, str, str, str, str, list[tuple[int, str]]]] = [
    (1001, "FEEDER_BETA_POSTERIORS", "SCI-01..08 Bayesian Gate Credibility & 95% CI", "اعتبار بیزی شاخه‌های علمی SCI-01..08 و بازه اطمینان ۹۵٪", "COMBO", "شاخه علمی / Science Branch", "اعتبار / Credibility", [(1, "COLUMN"), (2, "LINE"), (3, "LINE")]),
    (1002, "FEEDER_MARKOV_LIFECYCLE", "Absorbing Markov Lifecycle & 24h SLA Breach Hazard", "چرخه مارکوف جذب‌کننده و نرخ خطر نقض SLA در ۲۴ ساعت", "COLUMN", "وضعیت چرخه / Lifecycle State", "احتمال / Probability", [(2, "COLUMN"), (3, "COLUMN")]),
    (1003, "FEEDER_DAG_CASCADE", "DAG Cascade Risk vs Architectural Blast Radius (BRI)", "ریسک آبشاری گراف وابستگی در برابر شعاع اثر معماری (BRI)", "COMBO", "مخزن / Repository", "امتیاز ریسک / Risk Score (0-100)", [(1, "COLUMN"), (2, "COLUMN"), (3, "LINE")]),
    (1004, "FEEDER_BURNDOWN_FAN", "Monte-Carlo Technical Debt Burn-Down Fan (P50/P80/P95)", "پیش‌بینی مونت‌کارلو فرونشست بدهی فنی (P50/P80/P95)", "AREA", "افق زمانی / Horizon", "یافته‌های باز / Open Findings", [(1, "AREA"), (2, "AREA"), (3, "AREA"), (4, "AREA")]),
    (1005, "FEEDER_SHANNON_ENTROPY", "Shannon Specialist Entropy & Algorithmic Density", "آنتروپی شانون متخصصان و تراکم الگوریتم‌های قفل‌شده", "COMBO", "شاخه علمی / Science Branch", "آنتروپی و تراکم / Entropy & Density", [(1, "COLUMN"), (2, "LINE")]),
    (1006, "FEEDER_ZSCORE_CONTROL", "7-Metric Governance Z-Score Control (+/-2s & +/-3s)", "نمودار کنترل امتیاز Z هفت شاخص حاکمیتی (±2σ و ±3σ)", "LINE", "شاخص حاکمیت / Governance Metric", "انحراف معیار / Z-Score (Sigma)", [(1, "LINE"), (2, "LINE"), (3, "LINE"), (4, "LINE"), (5, "LINE")]),
]


def sanitize_sheet_cell(val: Any) -> Any:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return val
    if val is None:
        return ""
    txt = str(val).replace("\r\n", "\n").replace("\r", "\n")
    if txt in SEALED_CONSTANT_FROZENSET:
        return txt
    return f"'{txt}" if txt.startswith(("=", "+", "-", "@", "\t")) else txt


def _pad(row: list[Any]) -> list[Any]:
    return [sanitize_sheet_cell(x) for x in (list(row) + [""] * DASH_COLS)[:DASH_COLS]]


def build_dashboard_v3_rows(
    reg_doc: dict[str, Any], comp_doc: dict[str, Any], tasks_doc: dict[str, Any], audit_doc: dict[str, Any],
    signals: dict[str, Any], telemetry: dict[str, Any], forensic_count: int, historical_count: int, algo_count: int, now_iso: str,
) -> list[list[Any]]:
    _ = (comp_doc, tasks_doc, audit_doc, forensic_count, historical_count, algo_count)
    t1 = build_zone_a_rows(len(reg_doc.get("repositories") or []), signals, now_iso)
    sci_src = telemetry["sci_rows"]
    z_metrics = [str(zr[0]) for zr in telemetry["z_rows"]] or _Z_METRICS
    zb_r0 = 3 + len(t1)
    zd_r0 = zb_r0 + len(z_metrics) + 2
    t2_r0 = zd_r0 + len(sci_src) + 22
    t2, rmap = build_dynamic_tier2_feeders([str(r[0]) for r in sci_src], zd_r0, t2_r0)
    zb = build_dynamic_zone_b_rows(z_metrics, zb_r0, rmap["zscore"], rmap["fan"])
    zd = [["ZONE_D_SCIENCE_TAXONOMY", *BANNER_BILINGUAL_SUBTITLES["ZONE_D_SCIENCE_TAXONOMY"]], *build_zone_d_sci_rows(sci_src, zd_r0, rmap["beta"], rmap["entropy"])]
    zc = [["ZONE_C_EMBEDDED_CHARTS_DECK", *BANNER_BILINGUAL_SUBTITLES["ZONE_C_EMBEDDED_CHARTS_DECK"]], *[["", "", ""] for _ in range(21)]]
    return [_pad(r) for r in (t1 + zb + zd + zc + t2)]


def build_dashboard_visual_requests(sheet_id: int, matrix: list[list[Any]], sheet_meta: dict[str, Any]) -> list[dict[str, Any]]:
    idx_map = {str(r[0]): i for i, r in enumerate(matrix) if r and str(r[0])}
    is_ir = bool(matrix and len(matrix[0]) > 7 and str(matrix[0][7]).strip() == LANG_IR)
    reqs = build_navy_teal_theme_requests(sheet_id, matrix, sheet_meta)
    t2_s = idx_map.get("TIER_2_STATISTICAL_FEEDERS_START", 0)
    if t2_s > 0 and len(matrix) > t2_s:
        gr = {"sheetId": sheet_id, "dimension": "ROWS", "startIndex": t2_s, "endIndex": len(matrix)}
        reqs.extend([{"addDimensionGroup": {"range": gr}}, {"updateDimensionGroup": {"dimensionGroup": {"range": gr, "depth": 1, "collapsed": True}, "fields": "collapsed"}}])
    cids = {int(c["chartId"]) for c in (sheet_meta.get("charts") or []) if "chartId" in c}
    zc_r = idx_map.get("ZONE_C_EMBEDDED_CHARTS_DECK", 30) + 1
    f_bounds = sorted(idx_map[t] for _, t, *_ in CHART_DEFS if t in idx_map) + [len(matrix)]
    for p_i, (cid, tag, en_t, fa_t, ctype, x_l, y_l, cols) in enumerate(CHART_DEFS):
        tr, sr = idx_map[tag], idx_map[tag] + 1
        er = next(x for x in f_bounds if x > tr)
        ser = [{"series": {"sourceRange": {"sources": [{"sheetId": sheet_id, "startRowIndex": sr, "endRowIndex": er, "startColumnIndex": ci, "endColumnIndex": ci + 1}]}}, "targetAxis": "LEFT_AXIS", "colorStyle": {"rgbColor": CHART_SERIES_PALETTE[si % len(CHART_SERIES_PALETTE)]}, **({"type": st} if ctype == "COMBO" else {})} for si, (ci, st) in enumerate(cols)]
        pri_t, sub_t = (fa_t, en_t) if is_ir else (en_t, fa_t)
        spec = {"title": pri_t, "subtitle": sub_t, "hiddenDimensionStrategy": "SHOW_ALL", "backgroundColorStyle": {"rgbColor": WHITE}, "titleTextFormat": {"foregroundColorStyle": {"rgbColor": NAVY}, "bold": True, "fontSize": 10}, "subtitleTextFormat": {"foregroundColorStyle": {"rgbColor": TEAL}, "bold": False, "fontSize": 9}, "basicChart": {"chartType": ctype, "legendPosition": "BOTTOM_LEGEND", "headerCount": 1, "axis": [{"position": "BOTTOM_AXIS", "title": x_l}, {"position": "LEFT_AXIS", "title": y_l}], "domains": [{"domain": {"sourceRange": {"sources": [{"sheetId": sheet_id, "startRowIndex": sr, "endRowIndex": er, "startColumnIndex": 0, "endColumnIndex": 1}]}}}], "series": ser}}
        pos = {"overlayPosition": {"anchorCell": {"sheetId": sheet_id, "rowIndex": zc_r + (p_i // 2) * 7, "columnIndex": (p_i % 2) * 4}, "offsetXPixels": 12, "offsetYPixels": 10, "widthPixels": 660, "heightPixels": 272}}
        reqs.extend([{"updateChartSpec": {"chartId": cid, "spec": spec}}, {"updateEmbeddedObjectPosition": {"objectId": cid, "newPosition": pos, "fields": "*"}}] if cid in cids else [{"addChart": {"chart": {"chartId": cid, "spec": spec, "position": pos}}}])
    reqs.extend(build_h1_capsule_and_hover_requests(sheet_id, matrix, sheet_meta))
    return reqs
