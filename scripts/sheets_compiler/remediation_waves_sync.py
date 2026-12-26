"""12-Tab Title-Resolved Sheet Sync, RAW Remediation_Waves Checkboxes & Inquiry_Prompt_Bench Formulas (<= 125 LOC)."""
from __future__ import annotations

import hashlib
import hmac
import http.client
import json
import os
import time
import urllib.parse
from typing import Any

from sheets_compiler.gcp_auth import parse_a1_unprotected_range, sheets_api_request
from sheets_compiler.inquiry_prompt_tab import DECISION_ENUM, FORMULA_B16, FORMULA_D1, FORMULA_F1, FORMULA_H1


def allocate_next_sheet_id(used_ids: set[int]) -> int:
    small = [s for s in used_ids if 0 <= s < 10000]
    cand = (max(1010, max(small, default=1010)) + 1) if any(s >= 10000 for s in used_ids) else (max(used_ids, default=1000) + 1)
    while cand in used_ids:
        cand += 1
    used_ids.add(cand)
    return cand


def build_multi_range_protection(tab_spec: dict[str, Any], sheet_id: int, editors: list[str], max_rows: int = 2000) -> dict[str, Any]:
    prot: dict[str, Any] = {"range": {"sheetId": int(sheet_id)}, "description": f"WORLD-OF-METARANG Dual-Whitelist Lock [{tab_spec['sheet_name']}]", "warningOnly": False, "editors": {"users": [e for e in editors if e]}}
    raw_a1 = str(tab_spec.get("unprotected_a1") or "").strip()
    unprot = [r for part in raw_a1.split(",") if part.strip() and (r := parse_a1_unprotected_range(part.strip(), sheet_id, max_rows=max_rows))]
    if unprot:
        prot["unprotectedRanges"] = unprot
    return {"addProtectedRange": {"protectedRange": prot}}


def ensure_twelve_tabs_and_order(spreadsheet_id: str, token: str, contract: dict[str, Any], live_sheets: dict[str, dict[str, Any]], editors: list[str], req_fn=sheets_api_request) -> set[str]:
    created: set[str] = set()
    used_ids = {int(s["properties"]["sheetId"]) for s in live_sheets.values() if "sheetId" in (s.get("properties") or {})}
    for idx, tab_spec in enumerate(contract.get("tabs") or []):
        title = tab_spec["sheet_name"]
        if title not in live_sheets:
            new_sid = allocate_next_sheet_id(used_ids)
            cst, cbody = req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": [{"addSheet": {"properties": {"sheetId": new_sid, "title": title, "index": int(tab_spec.get("visual_index", idx)), "gridProperties": {"rowCount": 260, "columnCount": max(len(tab_spec.get("headers") or []), 18)}}}}]})
            if cst == 200:
                props = ((cbody.get("replies") or [{}])[0].get("addSheet") or {}).get("properties") or {"sheetId": new_sid, "title": title}
                live_sheets[title] = {"properties": props, "merges": []}; created.add(title)
                req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": [build_multi_range_protection(tab_spec, int(props["sheetId"]), editors)]})
    order_reqs = [{"updateSheetProperties": {"properties": {"sheetId": int(live_sheets[t["sheet_name"]]["properties"]["sheetId"]), "index": int(t.get("visual_index", i))}, "fields": "index"}} for i, t in enumerate(contract.get("tabs") or []) if t["sheet_name"] in live_sheets]
    if order_reqs:
        req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": order_reqs})
    return created


def _try_auto_dispatch_checked_row(row: list[Any], all_live: list[list[Any]]) -> tuple[bool, str]:
    host = urllib.parse.urlsplit(os.environ.get("WORKER_MERGE_BASE_URL", "https://world-of-metarang-governance-worker.qzparadisehossein.workers.dev").strip()).netloc
    secret = os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
    if not secret or not host.endswith(".workers.dev"):
        return False, ""
    step = int(str(row[1] or "1/1").split("/")[0] or 1)
    peers = [{"target_repo": r[4], "merge_seq": r[1], "pr_url": r[12], "merge_commit_sha": r[13]} for r in all_live if len(r) > 14 and r[0] == row[0] and int(str(r[1] or "9/9").split("/")[0] or 9) < step]
    body = json.dumps({"wave_id": row[0], "merge_seq": row[1], "target_repo": row[4], "pr_url": row[12], "expected_head_sha": row[13], "operator_citizen_id": "HM-2000001", "upstream_peers": peers}).encode("utf-8")
    ts = str(int(time.time()))
    sig = hmac.new(secret.encode("utf-8"), f"{ts}.".encode("utf-8") + body, hashlib.sha256).hexdigest()
    try:
        conn = http.client.HTTPSConnection(host, timeout=25)
        conn.request("POST", "/api/sheets-merge-dispatch", body=body, headers={"Content-Type": "application/json", "X-MetaRang-Timestamp": ts, "X-MetaRang-Signature-256": f"sha256={sig}", "User-Agent": "world-of-metarang-governance-worker"})
        resp = conn.getresponse(); doc = json.loads(resp.read().decode("utf-8") or "{}"); conn.close()
        return (True, f"MERGED @ {doc.get('merged_at_utc', '')} · squash_sha={str(doc.get('merge_commit_sha', ''))[:8]} · quorum=5/5") if (resp.status == 200 and doc.get("ok")) else (False, f"DISPATCH_REJECTED({resp.status}): {str(doc.get('error') or 'blocked')[:120]}")
    except Exception:
        return False, ""


def sync_remediation_waves_tab(spreadsheet_id: str, sheet_id: int, token: str, payload: dict[str, Any], req_fn=sheets_api_request) -> int:
    rst, rbody = req_fn("GET", spreadsheet_id, f"/values/{urllib.parse.quote('Remediation_Waves!A2:R200')}?valueRenderOption=FORMATTED_VALUE", token)
    live_rows = (rbody.get("values") or []) if rst == 200 else []
    live_by_repo = {str(r[4]).strip(): r for r in live_rows if len(r) > 4 and str(r[4]).strip()}
    out_rows: list[list[Any]] = []
    for src in payload.get("rows") or []:
        row, lr = list(src), live_by_repo.get(str(src[4]))
        if lr and len(lr) >= 15:
            l_st, l_tr, l_lg = str(lr[14]).strip().upper(), len(lr) > 15 and str(lr[15]).strip().upper() == "TRUE", (str(lr[16]).strip() if len(lr) > 16 else "")
            if l_st == "MERGED" or l_lg.startswith("MERGED @"):
                row[7], row[12], row[13], row[14], row[15], row[16] = "MERGED", lr[12], lr[13], "MERGED", False, l_lg
            elif l_tr and l_st == "READY_TO_MERGE" and len(lr) > 13 and lr[12] and lr[13]:
                ok, msg = _try_auto_dispatch_checked_row(lr, live_rows)
                if ok:
                    row[7], row[12], row[13], row[14], row[15], row[16] = "MERGED", lr[12], lr[13], "MERGED", False, msg
                elif msg:
                    row[15], row[16] = False, msg
        row[15] = False; out_rows.append(row)
    matrix = [list(payload["headers"])] + out_rows
    req_fn("POST", spreadsheet_id, f"/values/{urllib.parse.quote('Remediation_Waves!A1:Z250')}:clear", token, {})
    wst, _ = req_fn("PUT", spreadsheet_id, f"/values/{urllib.parse.quote(f'Remediation_Waves!A1:R{len(matrix)}')}?valueInputOption=RAW", token, {"range": f"Remediation_Waves!A1:R{len(matrix)}", "majorDimension": "ROWS", "values": matrix})
    if wst == 200 and len(matrix) >= 2:
        req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": [{"updateSheetProperties": {"properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 1}}, "fields": "gridProperties.frozenRowCount"}}, {"setDataValidation": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 15, "endColumnIndex": 16}}}, {"setDataValidation": {"range": {"sheetId": sheet_id, "startRowIndex": 1, "endRowIndex": len(matrix), "startColumnIndex": 15, "endColumnIndex": 16}, "rule": {"condition": {"type": "BOOLEAN"}, "strict": True, "showCustomUi": True}}}]})
    return wst


def sync_inquiry_prompt_bench_tab(spreadsheet_id: str, sheet_id: int, token: str, payload: dict[str, Any], wave_ids: list[str], merges: list[dict[str, Any]], req_fn=sheets_api_request) -> int:
    rst, rbody = req_fn("GET", spreadsheet_id, f"/values/{urllib.parse.quote('Inquiry_Prompt_Bench!A1:H18')}?valueRenderOption=FORMATTED_VALUE", token)
    live, grid = ((rbody.get("values") or []) if rst == 200 else []), [list(r) for r in (payload.get("rows") or [])]
    if live and len(live[0]) > 1 and str(live[0][1]).strip() in wave_ids:
        grid[0][1] = str(live[0][1]).strip()
    for r_i in range(3, min(13, len(grid))):
        if r_i < len(live) and len(live[r_i]) > 6 and str(live[r_i][6]).strip() in DECISION_ENUM:
            grid[r_i][6] = str(live[r_i][6]).strip()
        if r_i < len(live) and len(live[r_i]) > 7 and str(live[r_i][7]).strip():
            grid[r_i][7] = str(live[r_i][7])
    req_fn("POST", spreadsheet_id, f"/values/{urllib.parse.quote('Inquiry_Prompt_Bench!A1:Z40')}:clear", token, {})
    wst, _ = req_fn("PUT", spreadsheet_id, f"/values/{urllib.parse.quote(f'Inquiry_Prompt_Bench!A1:H{len(grid)}')}?valueInputOption=RAW", token, {"range": f"Inquiry_Prompt_Bench!A1:H{len(grid)}", "majorDimension": "ROWS", "values": grid})
    if wst != 200:
        return wst
    req_fn("POST", spreadsheet_id, "/values:batchUpdate", token, {"valueInputOption": "USER_ENTERED", "data": [{"range": "Inquiry_Prompt_Bench!D1", "values": [[FORMULA_D1]]}, {"range": "Inquiry_Prompt_Bench!F1", "values": [[FORMULA_F1]]}, {"range": "Inquiry_Prompt_Bench!H1", "values": [[FORMULA_H1]]}, {"range": "Inquiry_Prompt_Bench!B16", "values": [[FORMULA_B16]]}]})
    w_vals, d_vals = [{"userEnteredValue": w} for w in (wave_ids or ["WAVE-01"])], [{"userEnteredValue": d} for d in DECISION_ENUM]
    reqs: list[dict[str, Any]] = [{"unmergeCells": {"range": m}} for m in (merges or [])] + [
        {"updateSheetProperties": {"properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 3}}, "fields": "gridProperties.frozenRowCount"}},
        {"repeatCell": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": len(grid), "startColumnIndex": 0, "endColumnIndex": 8}, "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP"}}, "fields": "userEnteredFormat.wrapStrategy"}},
        {"mergeCells": {"range": {"sheetId": sheet_id, "startRowIndex": 15, "endRowIndex": 16, "startColumnIndex": 1, "endColumnIndex": 8}, "mergeType": "MERGE_ALL"}},
        {"mergeCells": {"range": {"sheetId": sheet_id, "startRowIndex": 16, "endRowIndex": 17, "startColumnIndex": 1, "endColumnIndex": 8}, "mergeType": "MERGE_ALL"}},
        {"setDataValidation": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 1, "endColumnIndex": 2}, "rule": {"condition": {"type": "ONE_OF_LIST", "values": w_vals}, "strict": True, "showCustomUi": True}}},
        {"setDataValidation": {"range": {"sheetId": sheet_id, "startRowIndex": 3, "endRowIndex": 13, "startColumnIndex": 6, "endColumnIndex": 7}, "rule": {"condition": {"type": "ONE_OF_LIST", "values": d_vals}, "strict": True, "showCustomUi": True}}},
    ]
    req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": reqs})
    return 200
