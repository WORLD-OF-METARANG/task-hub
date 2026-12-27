"""Clean Light Minimal Navy-Teal Executive Theme & 1,540px Non-Overlapping Grid for Page 1 (<= 125 LOC)."""
from __future__ import annotations

from typing import Any

DASH_COL_WIDTHS: tuple[int, ...] = (220, 260, 140, 130, 150, 165, 165, 310)
ZONE_C_ROW_HEIGHT_PX = 44
DEFAULT_ROW_HEIGHT_PX = 28

NAVY = {"red": 0.118, "green": 0.227, "blue": 0.373}       # #1E3A5F
TEAL = {"red": 0.051, "green": 0.580, "blue": 0.533}       # #0D9488
CYAN = {"red": 0.008, "green": 0.518, "blue": 0.780}       # #0284C7
AMBER = {"red": 0.851, "green": 0.467, "blue": 0.024}      # #D97706
SLATE_LINE = {"red": 0.392, "green": 0.455, "blue": 0.545} # #64748B
WHITE = {"red": 1.0, "green": 1.0, "blue": 1.0}            # #FFFFFF
ZEBRA = {"red": 0.973, "green": 0.980, "blue": 0.988}      # #F8FAFC
INK = {"red": 0.059, "green": 0.090, "blue": 0.165}        # #0F172A
BORDER_SOFT = {"red": 0.886, "green": 0.910, "blue": 0.941}# #E2E8F0
PILL_OK_BG = {"red": 0.863, "green": 0.988, "blue": 0.906} # #DCFCE7
PILL_OK_FG = {"red": 0.086, "green": 0.396, "blue": 0.204} # #166534
PILL_WN_BG = {"red": 0.996, "green": 0.953, "blue": 0.780} # #FEF3C7
PILL_WN_FG = {"red": 0.573, "green": 0.251, "blue": 0.055} # #92400E
CHART_SERIES_PALETTE = (NAVY, TEAL, CYAN, AMBER, SLATE_LINE)


def _rng(sid: int, r0: int, r1: int, c0: int, c1: int) -> dict[str, int]:
    return {"sheetId": sid, "startRowIndex": r0, "endRowIndex": r1, "startColumnIndex": c0, "endColumnIndex": c1}


def _dim_req(sid: int, dim: str, s: int, e: int, px: int, hidden: bool = False) -> dict[str, Any]:
    return {"updateDimensionProperties": {"range": {"sheetId": sid, "dimension": dim, "startIndex": s, "endIndex": e}, "properties": {"pixelSize": px, "hiddenByUser": hidden}, "fields": "pixelSize,hiddenByUser"}}


def _banner_bar_req(sid: int, row_idx: int, cols: int = 8) -> dict[str, Any]:
    teal_b = {"style": "SOLID_MEDIUM", "color": TEAL}
    return {"repeatCell": {"range": _rng(sid, row_idx, row_idx + 1, 0, cols), "cell": {"userEnteredFormat": {"backgroundColor": NAVY, "textFormat": {"foregroundColor": WHITE, "bold": True, "fontSize": 11}, "verticalAlignment": "MIDDLE", "wrapStrategy": "CLIP", "borders": {"bottom": teal_b}}}, "fields": "userEnteredFormat(backgroundColor,textFormat,verticalAlignment,wrapStrategy,borders)"}}


def _style_card_zone(sid: int, r0: int, r1: int, cols: int, wrap_col: int | None = None) -> list[dict[str, Any]]:
    if r1 <= r0:
        return []
    out: list[dict[str, Any]] = []
    for ri in range(r0, r1):
        bg = ZEBRA if (ri - r0) % 2 == 1 else WHITE
        out.append({"repeatCell": {"range": _rng(sid, ri, ri + 1, 0, cols), "cell": {"userEnteredFormat": {"backgroundColor": bg}}, "fields": "userEnteredFormat.backgroundColor"}})
    b_line = {"style": "SOLID", "color": BORDER_SOFT}
    out.append({"updateBorders": {"range": _rng(sid, r0, r1, 0, cols), "top": b_line, "bottom": b_line, "left": b_line, "right": b_line, "innerHorizontal": b_line, "innerVertical": b_line}})
    out.append({"repeatCell": {"range": _rng(sid, r0, r1, 0, 1), "cell": {"userEnteredFormat": {"textFormat": {"foregroundColor": INK, "bold": True, "fontSize": 10}}}, "fields": "userEnteredFormat.textFormat"}})
    if wrap_col is not None and wrap_col < cols:
        out.append({"repeatCell": {"range": _rng(sid, r0, r1, wrap_col, wrap_col + 1), "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP"}}, "fields": "userEnteredFormat.wrapStrategy"}})
    return out


def _float_fmt_req(sid: int, r0: int, r1: int, c0: int, c1: int) -> dict[str, Any]:
    return {"repeatCell": {"range": _rng(sid, r0, r1, c0, c1), "cell": {"userEnteredFormat": {"numberFormat": {"type": "NUMBER", "pattern": "0.00"}, "horizontalAlignment": "RIGHT"}}, "fields": "userEnteredFormat(numberFormat,horizontalAlignment)"}}


def build_navy_teal_theme_requests(sheet_id: int, matrix: list[list[Any]], sheet_meta: dict[str, Any]) -> list[dict[str, Any]]:
    idx_map = {str(r[0]): i for i, r in enumerate(matrix) if r and str(r[0])}
    zb_r = idx_map.get("ZONE_B_EXECUTIVE_PULSE_KPIS", 22)
    zd_r = idx_map.get("ZONE_D_SCIENCE_TAXONOMY", 31)
    zc_hdr = idx_map.get("ZONE_C_EMBEDDED_CHARTS_DECK", 40)
    zc_r = zc_hdr + 1
    t2_s = idx_map.get("TIER_2_STATISTICAL_FEEDERS_START", zc_r + 21)
    reset_rows = max(250, len(matrix))

    reqs: list[dict[str, Any]] = [{"unmergeCells": {"range": m}} for m in (sheet_meta.get("merges") or [])]
    reqs.extend({"deleteConditionalFormatRule": {"sheetId": sheet_id, "index": i}} for i in range(len(sheet_meta.get("conditionalFormats") or []) - 1, -1, -1))
    for rg in sheet_meta.get("rowGroups") or []:
        if rg.get("range"):
            for _ in range(max(1, int(rg.get("depth", 1)))):
                reqs.append({"deleteDimensionGroup": {"range": rg["range"]}})

    reqs.append({"updateSheetProperties": {"properties": {"sheetId": sheet_id, "gridProperties": {"hideGridlines": True, "frozenRowCount": 1}}, "fields": "gridProperties(hideGridlines,frozenRowCount)"}})

    no_b = {"style": "NONE"}
    reqs.append({"repeatCell": {"range": _rng(sheet_id, 0, 250, 0, 26), "cell": {"userEnteredFormat": {"backgroundColor": WHITE, "borders": {"top": no_b, "bottom": no_b, "left": no_b, "right": no_b}, "textFormat": {"foregroundColor": INK, "fontSize": 10, "bold": False, "italic": False}, "verticalAlignment": "MIDDLE", "horizontalAlignment": "LEFT", "wrapStrategy": "CLIP", "numberFormat": {"type": "NUMBER", "pattern": "General"}}}, "fields": "userEnteredFormat(backgroundColor,borders,textFormat,verticalAlignment,horizontalAlignment,wrapStrategy)"}})
    reqs.append(_dim_req(sheet_id, "ROWS", 0, reset_rows, DEFAULT_ROW_HEIGHT_PX, hidden=False))

    for ci, px in enumerate(DASH_COL_WIDTHS):
        reqs.append(_dim_req(sheet_id, "COLUMNS", ci, ci + 1, px, hidden=False))
    for h_row in (0, zb_r, zd_r, zc_hdr):
        if 0 <= h_row < reset_rows:
            reqs.append(_dim_req(sheet_id, "ROWS", h_row, h_row + 1, 34, hidden=False))
    reqs.append(_dim_req(sheet_id, "ROWS", zc_r, zc_r + 21, ZONE_C_ROW_HEIGHT_PX, hidden=False))

    for bar_r in (0, zb_r, zd_r, zc_hdr, t2_s):
        if 0 <= bar_r < len(matrix):
            reqs.append(_banner_bar_req(sheet_id, bar_r, 8))

    reqs.extend(_style_card_zone(sheet_id, 1, zb_r, 3, wrap_col=2))
    reqs.extend(_style_card_zone(sheet_id, zb_r + 1, zd_r, 8, wrap_col=7))
    reqs.extend(_style_card_zone(sheet_id, zd_r + 1, zc_hdr, 8))

    if zd_r > zb_r + 1:
        reqs.append(_float_fmt_req(sheet_id, zb_r + 1, zd_r, 3, 4))
        st_rng = [_rng(sheet_id, zb_r + 1, zd_r, 4, 5)]
        for idx_r, (kw, bg, fg) in enumerate((("IN_CONTROL", PILL_OK_BG, PILL_OK_FG), ("WARN_2SIGMA", PILL_WN_BG, PILL_WN_FG))):
            reqs.append({"addConditionalFormatRule": {"index": idx_r, "rule": {"ranges": st_rng, "booleanRule": {"condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": kw}]}, "format": {"backgroundColor": bg, "textFormat": {"foregroundColor": fg, "bold": True}}}}}})
    if zc_hdr > zd_r + 1:
        reqs.append(_float_fmt_req(sheet_id, zd_r + 1, zc_hdr, 4, 6))
        reqs.append(_float_fmt_req(sheet_id, zd_r + 1, zc_hdr, 7, 8))
    return reqs
