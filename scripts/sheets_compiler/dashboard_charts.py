"""EN-Only Uncluttered Two-Tier Dashboard_Summary Builder & SHOW_ALL 6-Chart Sheets Specs (<= 130 LOC)."""
from __future__ import annotations

import re
from typing import Any

from sheets_compiler.dashboard_formulas import build_zone_a_rows, build_zone_d_sci_rows
from sheets_compiler.dashboard_theme import CHART_SERIES_PALETTE, NAVY, WHITE, build_navy_teal_theme_requests

DASH_COLS = 8
_ALLOWED_FUNCS = frozenset({
    "SPARKLINE", "IFERROR", "IF", "COUNTA", "COUNTIF", "COUNTIFS", "SUM", "SUMIF", "SUMIFS",
    "AVERAGEIF", "AVERAGEIFS", "ROUND", "INDEX", "MATCH", "UNIQUE", "FILTER", "LEFT", "LEN", "MAX", "MIN",
})
_BLOCKED_TOKENS_RE = re.compile(r"(?:IMPORT|WEBSERVICE|HYPERLINK|GOOGLEFINANCE|INDIRECT|CMD|DDE|HTTP://|HTTPS://)", re.IGNORECASE)
_OUTER_CALL_RE = re.compile(r"^=([A-Z]+)\(")
_ANY_CALL_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_.]*)\s*\(")
_ALLOWED_UNQUOTED_RE = re.compile(r"^[A-Za-z0-9_!:$,.<>=+*&/ ()-]+$")
CHART_DEFS: list[tuple[int, str, str, str, str, str, list[tuple[int, str]]]] = [
    (1001, "FEEDER_BETA_POSTERIORS", "SCI-01..08 Bayesian Gate Credibility & 95% CI", "COMBO", "Science Branch", "Credibility", [(1, "COLUMN"), (2, "LINE"), (3, "LINE")]),
    (1002, "FEEDER_MARKOV_LIFECYCLE", "Absorbing Markov Lifecycle & 24h SLA Breach Hazard", "COLUMN", "Lifecycle State", "Probability", [(2, "COLUMN"), (3, "COLUMN")]),
    (1003, "FEEDER_DAG_CASCADE", "DAG Cascade Risk vs Architectural Blast Radius (BRI)", "COMBO", "Repository", "Risk Score (0-100)", [(1, "COLUMN"), (2, "COLUMN"), (3, "LINE")]),
    (1004, "FEEDER_BURNDOWN_FAN", "Monte-Carlo Technical Debt Burn-Down Fan (P50/P80/P95)", "AREA", "Horizon", "Open Findings", [(1, "AREA"), (2, "AREA"), (3, "AREA"), (4, "AREA")]),
    (1005, "FEEDER_SHANNON_ENTROPY", "Shannon Specialist Entropy & Algorithmic Density", "COMBO", "Science Branch", "Entropy / Density", [(1, "COLUMN"), (2, "LINE")]),
    (1006, "FEEDER_ZSCORE_CONTROL", "7-Metric Governance Z-Score Control (+/-2s & +/-3s)", "LINE", "Governance Metric", "Z-Score (Sigma)", [(1, "LINE"), (2, "LINE"), (3, "LINE"), (4, "LINE"), (5, "LINE")]),
]


def _is_trusted_internal_formula(txt: str) -> bool:
    if any(ord(c) < 32 for c in txt) or _BLOCKED_TOKENS_RE.search(txt):
        return False
    m0 = _OUTER_CALL_RE.match(txt)
    if not m0 or m0.group(1) not in _ALLOWED_FUNCS:
        return False
    unquoted: list[str] = []
    in_q, i, n = False, 1, len(txt)
    while i < n:
        ch = txt[i]
        if ch == '"':
            if in_q and i + 1 < n and txt[i + 1] == '"':
                i += 2; continue
            in_q = not in_q
        elif not in_q:
            unquoted.append(ch)
        i += 1
    if in_q:
        return False
    body = "".join(unquoted)
    if not _ALLOWED_UNQUOTED_RE.fullmatch(body):
        return False
    depth = 0
    for ch in body:
        depth += (1 if ch == "(" else (-1 if ch == ")" else 0))
        if depth < 0:
            return False
    if depth != 0:
        return False
    calls = _ANY_CALL_RE.findall(body)
    return bool(calls) and all(fn.upper() in _ALLOWED_FUNCS for fn in calls)


def sanitize_sheet_cell(val: Any) -> Any:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return val
    if val is None:
        return ""
    txt = str(val).replace("\r\n", "\n").replace("\r", "\n")
    if txt.startswith("=") and _is_trusted_internal_formula(txt):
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
    t2: list[list[Any]] = [["TIER_2_STATISTICAL_FEEDERS_START", "COLLAPSED_GROUP", "Machine-readable statistical feeders driving Charts 1001..1006"]]
    for tag, hdr, f_rows in [
        ("FEEDER_BETA_POSTERIORS", ["sci_branch", "posterior_mean", "ci95_low", "ci95_high", "alpha_param", "beta_param", "algo_density"], telemetry["beta_rows"]),
        ("FEEDER_MARKOV_LIFECYCLE", ["lifecycle_state", "expected_steps", "completion_prob", "sla_breach_hazard_24h", "active_tasks", "dwell_hours", "hazard_pct"], telemetry["markov_rows"]),
        ("FEEDER_DAG_CASCADE", ["repo_slug", "bri_blast_radius", "dag_cascade_prob_pct", "criticality_score", "open_findings", "ancestors", "descendants"], telemetry["dag_rows"]),
        ("FEEDER_BURNDOWN_FAN", ["horizon_label", "p50_median_open", "p80_upper_open", "p95_worst_open", "deterministic_target", "daily_velocity", "horizon_day"], telemetry["fan_rows"]),
        ("FEEDER_SHANNON_ENTROPY", ["sci_branch", "shannon_entropy_norm", "algo_density", "repo_share_pct", "finding_share_pct", "specialists", "health_index"], telemetry["entropy_rows"]),
        ("FEEDER_ZSCORE_CONTROL", ["governance_metric", "z_score", "upper_2sigma", "lower_2sigma", "upper_3sigma", "lower_3sigma", "live_value"], telemetry["z_rows"]),
    ]:
        t2.extend([[tag, len(f_rows), "Statistical feeder block"], hdr, *f_rows])
    z_rows, sci_src = telemetry["z_rows"], telemetry["sci_rows"]
    t2_row1 = 2 + len(t1) + (len(z_rows) + 2) + (len(sci_src) + 1) + 22
    z_off = next(i for i, r in enumerate(t2) if r and r[0] == "FEEDER_ZSCORE_CONTROL") + 2
    fan_r1 = t2_row1 + next(i for i, r in enumerate(t2) if r and r[0] == "FEEDER_BURNDOWN_FAN") + 2
    zb = [["ZONE_B_EXECUTIVE_PULSE_KPIS", "live_value", "control_band", "z_score", "control_status", "branch_parity", "sparkline_trend", "notes"]]
    for idx, zr in enumerate(z_rows):
        sr = t2_row1 + z_off + idx
        zb.append([f"KPI_{zr[0]}", zr[6], "2.0s Control Band", zr[1], "IN_CONTROL" if abs(zr[1]) <= 2.0 else "WARN_2SIGMA", "55/55 Protected", f"=SPARKLINE(B{sr}:G{sr})", f"Standardized Z-score for {zr[0]}"])
    zb.append(["KPI_BRANCH_PARITY", "55/55", "100% Enforced", 0.0, "IN_CONTROL", "55/55 Protected", f"=SPARKLINE(B{fan_r1}:B{fan_r1+5})", "Protected branches across active mesh"])
    zd = [["ZONE_D_SCIENCE_TAXONOMY", "branch_name_en", "repo_count", "algo_count", "beta_credibility_mean", "shannon_entropy_norm", "open_crit_high", "mean_criticality_score"], *build_zone_d_sci_rows(sci_src, first_sci_row1=3 + len(t1) + len(zb))]
    zc = [["ZONE_C_EMBEDDED_CHARTS_DECK", "Charts 1001..1006 Anchor Region", "21 Reserved 44px Canvas Rows Above Tier-2"], *[["", "", ""] for _ in range(21)]]
    return [_pad(r) for r in (t1 + zb + zd + zc + t2)]


def build_dashboard_visual_requests(sheet_id: int, matrix: list[list[Any]], sheet_meta: dict[str, Any]) -> list[dict[str, Any]]:
    idx_map = {str(r[0]): i for i, r in enumerate(matrix) if r and str(r[0])}
    reqs = build_navy_teal_theme_requests(sheet_id, matrix, sheet_meta)
    t2_s = idx_map.get("TIER_2_STATISTICAL_FEEDERS_START", 0)
    if t2_s > 0 and len(matrix) > t2_s:
        gr = {"sheetId": sheet_id, "dimension": "ROWS", "startIndex": t2_s, "endIndex": len(matrix)}
        reqs.extend([{"addDimensionGroup": {"range": gr}}, {"updateDimensionGroup": {"dimensionGroup": {"range": gr, "depth": 1, "collapsed": True}, "fields": "collapsed"}}])
    cids = {int(c["chartId"]) for c in (sheet_meta.get("charts") or []) if "chartId" in c}
    zc_r = idx_map.get("ZONE_C_EMBEDDED_CHARTS_DECK", 30) + 1
    for p_i, (cid, tag, title, ctype, x_l, y_l, cols) in enumerate(CHART_DEFS):
        tr = idx_map[tag]
        sr, er = tr + 1, tr + 2 + int(matrix[tr][1])
        ser = [{"series": {"sourceRange": {"sources": [{"sheetId": sheet_id, "startRowIndex": sr, "endRowIndex": er, "startColumnIndex": ci, "endColumnIndex": ci + 1}]}}, "targetAxis": "LEFT_AXIS", "colorStyle": {"rgbColor": CHART_SERIES_PALETTE[si % len(CHART_SERIES_PALETTE)]}, **({"type": st} if ctype == "COMBO" else {})} for si, (ci, st) in enumerate(cols)]
        spec = {"title": title, "hiddenDimensionStrategy": "SHOW_ALL", "backgroundColorStyle": {"rgbColor": WHITE}, "titleTextFormat": {"foregroundColorStyle": {"rgbColor": NAVY}, "bold": True, "fontSize": 10}, "basicChart": {"chartType": ctype, "legendPosition": "BOTTOM_LEGEND", "headerCount": 1, "axis": [{"position": "BOTTOM_AXIS", "title": x_l}, {"position": "LEFT_AXIS", "title": y_l}], "domains": [{"domain": {"sourceRange": {"sources": [{"sheetId": sheet_id, "startRowIndex": sr, "endRowIndex": er, "startColumnIndex": 0, "endColumnIndex": 1}]}}}], "series": ser}}
        pos = {"overlayPosition": {"anchorCell": {"sheetId": sheet_id, "rowIndex": zc_r + (p_i // 2) * 7, "columnIndex": (p_i % 2) * 4}, "offsetXPixels": 12, "offsetYPixels": 10, "widthPixels": 660, "heightPixels": 272}}
        reqs.extend([{"updateChartSpec": {"chartId": cid, "spec": spec}}, {"updateEmbeddedObjectPosition": {"objectId": cid, "newPosition": pos, "fields": "*"}}] if cid in cids else [{"addChart": {"chart": {"chartId": cid, "spec": spec, "position": pos}}}])
    return reqs
