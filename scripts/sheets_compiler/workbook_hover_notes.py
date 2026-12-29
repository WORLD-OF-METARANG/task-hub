"""Single-Batch 16-Tab Hover Cell Notes, Safe Trailing-Col Trim & Template_Schema Validations (<= 122 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sheets_compiler.execution_failures_tab import build_execution_failures_validation_requests
from sheets_compiler.tab_top_monitors import build_row2_monitor_style_requests

GLOSSARY_PATH = Path(__file__).resolve().parents[2] / "schema/workbook-16tab-hover-glossary.json"
NOTE_PREFIXES_6 = (
    "📘 عنوان کامل:",
    "💡 توضیح ساده (ویژه دانشجو/تازه‌وارد):",
    "🧪 مثال خوانش:",
    "🔹 مبدأ داده:",
    "🔹 مسیر اتوماسیون:",
    "🔹 فرمول/اثر داوری:",
)
_TPL_LEVELS = ("mandatory", "recommended", "optional")
_TPL_TYPES = ("input", "dropdown", "textarea", "checkboxes")


def load_workbook_hover_glossary() -> dict[str, Any]:
    return json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))


def _note_update_row(sheet_id: int, row_idx: int, start_col: int, notes: list[str]) -> dict[str, Any]:
    return {
        "updateCells": {
            "range": {"sheetId": int(sheet_id), "startRowIndex": row_idx, "endRowIndex": row_idx + 1, "startColumnIndex": start_col, "endColumnIndex": start_col + len(notes)},
            "rows": [{"values": [{"note": n} for n in notes]}],
            "fields": "note",
        }
    }


def build_template_schema_validation_requests(sheet_id: int, row_count: int) -> list[dict[str, Any]]:
    end_r = max(3, int(row_count))
    bool_rule = {"condition": {"type": "BOOLEAN"}, "strict": True, "showCustomUi": True}
    lvl_rule = {"condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": v} for v in _TPL_LEVELS]}, "strict": True, "showCustomUi": True}
    typ_rule = {"condition": {"type": "ONE_OF_LIST", "values": [{"userEnteredValue": v} for v in _TPL_TYPES]}, "strict": True, "showCustomUi": True}
    reqs: list[dict[str, Any]] = [
        {"setDataValidation": {"range": {"sheetId": int(sheet_id), "startRowIndex": 0, "endRowIndex": 2, "startColumnIndex": 0, "endColumnIndex": 12}}},
    ]
    for col_i, rule in ((0, bool_rule), (6, lvl_rule), (7, typ_rule), (11, bool_rule)):
        reqs.append({"setDataValidation": {"range": {"sheetId": int(sheet_id), "startRowIndex": 2, "endRowIndex": end_r, "startColumnIndex": col_i, "endColumnIndex": col_i + 1}, "rule": rule}})
    return reqs


def build_workbook_single_batch_ux_requests(
    contract: dict[str, Any],
    live_sheets: dict[str, dict[str, Any]],
    tab_dims: dict[str, tuple[int, int]],
    inquiry_rows: list[list[Any]] | None = None,
) -> list[dict[str, Any]]:
    glossary = load_workbook_hover_glossary()
    tabs_g, q_g = glossary.get("tabs") or {}, glossary.get("inquiry_questions") or {}
    reqs: list[dict[str, Any]] = []
    for tab_spec in contract.get("tabs") or []:
        tid, title = str(tab_spec["tab_id"]), str(tab_spec["sheet_name"])
        if title not in live_sheets:
            continue
        sh_props = live_sheets[title].get("properties") or {}
        sid = int(sh_props["sheetId"])
        gp = sh_props.get("gridProperties") or {}
        live_c = int(gp.get("columnCount") or 0)
        exp_r, exp_c = tab_dims.get(title, (len(inquiry_rows or []) or 25, 8 if tid == "dashboard_summary" else len(tab_spec.get("headers") or [])))
        if live_c > exp_c >= 1:
            reqs.append({"deleteDimension": {"range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": exp_c, "endIndex": live_c}}})
        if tid == "dashboard_summary":
            continue
        h_map = ((tabs_g.get(tid) or {}).get("headers")) or {}
        hdrs = list(tab_spec.get("headers") or [])
        clr_r = min(max(exp_r, 30), int(gp.get("rowCount") or max(exp_r, 30)))
        reqs.append({"repeatCell": {"range": {"sheetId": sid, "startRowIndex": 0, "endRowIndex": min(clr_r, 30), "startColumnIndex": 0, "endColumnIndex": len(hdrs)}, "cell": {"note": ""}, "fields": "note"}})
        if tid == "inquiry_prompt_bench":
            top_notes = [
                h_map.get("QUESTION_ID", ""), "", h_map.get("ARBITER_AND_LAW_CODES", ""), "",
                h_map.get("AUTO_WAVE_SIGNAL_CONTEXT", ""), "", h_map.get("HUMAN_DECISION", ""), "",
            ]
            reqs.append(_note_update_row(sid, 0, 0, top_notes))
            reqs.append(_note_update_row(sid, 2, 0, [h_map.get(h, "") for h in hdrs]))
            for r_i, row in enumerate(inquiry_rows or []):
                qid = str(row[0]).strip() if row else ""
                if qid in q_g:
                    reqs.append(_note_update_row(sid, r_i, 0, [q_g[qid]]))
        else:
            reqs.append(_note_update_row(sid, 0, 0, [h_map.get(h, "") for h in hdrs]))
            reqs.extend(build_row2_monitor_style_requests(sid, len(hdrs), title))
        if tid == "template_schema":
            reqs.extend(build_template_schema_validation_requests(sid, exp_r))
        elif tid == "execution_failures_ledger":
            reqs.extend(build_execution_failures_validation_requests(sid, exp_r))
    return reqs
