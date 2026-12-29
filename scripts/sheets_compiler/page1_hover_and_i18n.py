"""Page-1 Sticky IR/EN Language Capsule, Sealed Bilingual Formulas & Hover Cell Notes (<= 124 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sheets_compiler.dashboard_theme import TEAL, WHITE

PAGE1_SPEC: dict[str, Any] = json.loads((Path(__file__).resolve().parents[2] / "schema/page1-hover-notes-and-i18n.json").read_text(encoding="utf-8"))
LANG_IR, LANG_EN = "🇮🇷 IR", "🌐 EN"
LANG_HEADER, LANG_OPTIONS = str(PAGE1_SPEC["capsule"]["header_label"]), (LANG_IR, LANG_EN)
_ZB_LABELS: dict[str, str] = PAGE1_SPEC["zone_b_note_labels"]
ASCII_TO_UTF8_MAP: dict[str, str] = {}


def _q(txt: str) -> str:
    return '"' + txt.replace('"', '""') + '"'


def _ascii_lit(txt: str) -> str:
    if not txt:
        return '""'
    toks, buf = [], []
    for ch in txt:
        cp = ord(ch)
        if (0x0590 <= cp <= 0x08FF) or cp in (0x200C, 0x200D, 0x200E, 0x200F):
            if buf:
                toks.append(_q("".join(buf))); buf.clear()
            toks.append(f"UNICHAR({cp})")
        else:
            buf.append(ch)
    if buf:
        toks.append(_q("".join(buf)))
    return "&".join(toks)


def _reg(fa_parts: list[dict[str, str]], en_expr: str) -> str:
    fa_asc = "&".join(_ascii_lit(p["t"]) if "t" in p else p["f"] for p in fa_parts)
    fa_utf = "&".join(_q(p["t"]) if "t" in p else p["f"] for p in fa_parts)
    asc_f, utf_f = f'=IF($H$1="{LANG_IR}",{fa_asc},{en_expr})', f'=IF($H$1="{LANG_IR}",{fa_utf},{en_expr})'
    ASCII_TO_UTF8_MAP[asc_f] = utf_f
    return asc_f


ZONE_A_BILINGUAL_NOTES: dict[str, str] = {k: _reg(v["fa_parts"], v["en_expr"]) for k, v in PAGE1_SPEC["zone_a_notes"].items()}
ZONE_D_BILINGUAL_TITLES: dict[str, str] = {k: _reg([{"t": v["fa"]}], _q(v["en"])) for k, v in PAGE1_SPEC["zone_d_branches"].items()}
BANNER_BILINGUAL_SUBTITLES: dict[str, list[str]] = {tag: [_reg([{"t": fa}], _q(en)) for fa, en in pairs] for tag, pairs in PAGE1_SPEC["banner_subtitles"].items()}


def zone_b_bilingual_note(metric_key: str, r: int, sr: int = 0) -> str:
    if metric_key == "BRANCH_PARITY":
        return _reg([{"t": _ZB_LABELS["parity_prefix_fa"]}, {"f": f"B{r}"}, {"t": _ZB_LABELS["parity_status_mid_fa"]}, {"f": f"E{r}"}], f'"Protected: "&B{r}&" | Status: "&E{r}')
    fp = [{"t": _ZB_LABELS["kpi_live_prefix_fa"]}, {"f": f"A{r}"}, {"t": "="}, {"f": f"G{sr}"}, {"t": _ZB_LABELS["kpi_z_mid_fa"]}, {"f": f'TEXT(D{r},"0.00")'}, {"t": " ("}, {"f": f"E{r}"}, {"t": ")"}]
    return _reg(fp, f'"Live "&A{r}&"="&G{sr}&" | z="&TEXT(D{r},"0.00")&" ("&E{r}&")"')


for _t1 in (32, 33, 34, 35, 38, 39):
    _zb0 = 3 + _t1
    for _off in (89, 90, 91):
        for _i, _mk in enumerate(("GPI", "CDR", "AOR", "TTFG", "BRI", "CCR", "DCR")):
            zone_b_bilingual_note(_mk, _zb0 + _i, _zb0 + _off + _i)
    zone_b_bilingual_note("BRANCH_PARITY", _zb0 + 7)

PAGE1_SEALED_FORMULAS: frozenset[str] = frozenset(ASCII_TO_UTF8_MAP.keys()) | frozenset(ASCII_TO_UTF8_MAP.values())
SEALED_FORMULAS: frozenset[str] = PAGE1_SEALED_FORMULAS


def resolve_active_page1_lang(live_rows: list[list[Any]]) -> str:
    cand = str(live_rows[0][7]).strip() if (live_rows and len(live_rows[0]) > 7) else ""
    return cand if cand in LANG_OPTIONS else LANG_EN


def build_page1_row1(live_rows: list[list[Any]]) -> list[str]:
    return ["metric_key", "metric_value", "notes", "", "", "", LANG_HEADER, resolve_active_page1_lang(live_rows)]


def upgrade_page1_bilingual_row(row: list[Any]) -> list[Any]:
    return [ASCII_TO_UTF8_MAP.get(c, c) if isinstance(c, str) else c for c in row]


def build_page1_h1_protection_requests(sheet_id: int, sheet_meta: dict[str, Any]) -> list[dict[str, Any]]:
    h1, out = {"sheetId": int(sheet_id), "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 7, "endColumnIndex": 8}, []
    for pr in sheet_meta.get("protectedRanges") or []:
        pid, rng = pr.get("protectedRangeId"), (pr.get("range") or {})
        if pid is None or pr.get("warningOnly") or any(k in rng for k in ("startRowIndex", "endRowIndex", "startColumnIndex", "endColumnIndex")):
            continue
        cur = pr.get("unprotectedRanges") or []
        if not (len(cur) == 1 and all(int(cur[0].get(k, -1)) == v for k, v in h1.items())):
            out.append({"updateProtectedRange": {"protectedRange": {"protectedRangeId": pid, "unprotectedRanges": [h1]}, "fields": "unprotectedRanges"}})
    return out


def build_h1_capsule_and_hover_requests(sheet_id: int, matrix: list[list[Any]], sheet_meta: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    gp = ((sheet_meta or {}).get("properties") or {}).get("gridProperties") or {}
    max_r, max_c = int(gp.get("rowCount") or 260), int(gp.get("columnCount") or 26)
    clr_r, clr_c = min(145, max_r), min(8, max_c)
    h1_rng = {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 7, "endColumnIndex": 8}
    reqs: list[dict[str, Any]] = [
        {"repeatCell": {"range": h1_rng, "cell": {"userEnteredFormat": {"backgroundColor": TEAL, "horizontalAlignment": "CENTER", "verticalAlignment": "MIDDLE", "textFormat": {"foregroundColor": WHITE, "bold": True, "fontSize": 10}}}, "fields": "userEnteredFormat(backgroundColor,horizontalAlignment,verticalAlignment,textFormat)"}},
        {"setDataValidation": {"range": h1_rng, "rule": {"condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": LANG_IR}, {"userEnteredValue": LANG_EN}]}, "strict": True, "showCustomUi": True}}},
        {"repeatCell": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": clr_r, "startColumnIndex": 0, "endColumnIndex": clr_c}, "cell": {"note": ""}, "fields": "note"}},
    ]
    hn, notes_map = PAGE1_SPEC["hover_notes"], {(0, int(c)): txt for c, txt in PAGE1_SPEC["hover_notes"]["row1_headers"].items()}
    for r_i, row in enumerate(matrix[1:], 1):
        k = str(row[0]).strip() if row else ""
        if k in hn["zone_a"]:
            notes_map[(r_i, 0)] = notes_map[(r_i, 1)] = hn["zone_a"][k]
        elif k in ("ZONE_B_EXECUTIVE_PULSE_KPIS", "ZONE_D_SCIENCE_TAXONOMY"):
            src = hn["zone_b_headers"] if k.startswith("ZONE_B") else hn["zone_d_headers"]
            for c_s, txt in src.items():
                notes_map[(r_i, int(c_s))] = txt
        elif k in hn["zone_b_kpis"]:
            notes_map[(r_i, 0)] = notes_map[(r_i, 1)] = hn["zone_b_kpis"][k]
        elif k in hn["zone_d_sci"]:
            notes_map[(r_i, 0)] = notes_map[(r_i, 1)] = hn["zone_d_sci"][k]
        for c_i in range(3):
            if f"{k}:{c_i}" in hn["zone_c_and_feeders"]:
                notes_map[(r_i, c_i)] = hn["zone_c_and_feeders"][f"{k}:{c_i}"]
    for (r_i, c_i), txt in sorted(notes_map.items()):
        if 0 <= r_i < min(len(matrix), max_r) and 0 <= c_i < clr_c:
            reqs.append({"repeatCell": {"range": {"sheetId": sheet_id, "startRowIndex": r_i, "endRowIndex": r_i + 1, "startColumnIndex": c_i, "endColumnIndex": c_i + 1}, "cell": {"note": txt}, "fields": "note"}})
    return reqs
