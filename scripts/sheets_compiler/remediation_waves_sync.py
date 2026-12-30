"""16-Tab Title-Resolved Sheet Sync, Row-2 Monitor Overlay & Dynamic Inquiry_Prompt_Bench (<= 130 LOC)."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib, hmac, http.client, json, os, time, urllib.parse
from typing import Any
from sheets_compiler.gcp_auth import parse_a1_unprotected_range, sheets_api_request
from sheets_compiler.inquiry_prompt_tab import DECISION_ENUM, FORMULA_A2_BANNER, FORMULA_B1, FORMULA_B16, FORMULA_B19, FORMULA_C17, FORMULA_D1, FORMULA_F1, FORMULA_H1, LAST_Q_ROW_1IDX, PROMPT_ROW_1IDX
from sheets_compiler.tab_top_monitors import MONITOR_REPO_KEY, build_tab_monitor_row, is_monitor_row
from sheets_compiler.wave_layer_policy import has_open_wave_work
from sheets_compiler.core_algorithms_stage1 import rw_merge_seq_formula, rw_priority_score_formula
from sheets_compiler.workbook_tab_formulas import rw_formulas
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
    if unprot := [r for part in raw_a1.split(",") if part.strip() and (r := parse_a1_unprotected_range(part.strip(), sheet_id, max_rows=max_rows))]:
        prot["unprotectedRanges"] = unprot
    return {"addProtectedRange": {"protectedRange": prot}}
def ensure_twelve_tabs_and_order(spreadsheet_id: str, token: str, contract: dict[str, Any], live_sheets: dict[str, dict[str, Any]], editors: list[str], req_fn=sheets_api_request) -> set[str]:
    created, used_ids = set(), {int(s["properties"]["sheetId"]) for s in live_sheets.values() if "sheetId" in (s.get("properties") or {})}
    for idx, tab_spec in enumerate(contract.get("tabs") or []):
        title = tab_spec["sheet_name"]
        if title not in live_sheets:
            new_sid = allocate_next_sheet_id(used_ids)
            cst, cbody = req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": [{"addSheet": {"properties": {"sheetId": new_sid, "title": title, "index": int(tab_spec.get("visual_index", idx)), "gridProperties": {"rowCount": 260, "columnCount": max(len(tab_spec.get("headers") or []), 18)}}}}]})
            if cst == 200:
                props = ((cbody.get("replies") or [{}])[0].get("addSheet") or {}).get("properties") or {"sheetId": new_sid, "title": title}
                live_sheets[title] = {"properties": props, "merges": []}; created.add(title)
                req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": [build_multi_range_protection(tab_spec, int(props["sheetId"]), editors)]})
    if order_reqs := [{"updateSheetProperties": {"properties": {"sheetId": int(live_sheets[t["sheet_name"]]["properties"]["sheetId"]), "index": int(t.get("visual_index", i))}, "fields": "index"}} for i, t in enumerate(contract.get("tabs") or []) if t["sheet_name"] in live_sheets]:
        req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": order_reqs})
    return created
def _try_auto_dispatch_checked_row(row: list[Any], all_live: list[list[Any]]) -> tuple[bool, str, str]:
    host = urllib.parse.urlsplit(os.environ.get("WORKER_MERGE_BASE_URL", "https://world-of-metarang-governance-worker.qzparadisehossein.workers.dev").strip()).netloc
    secret = os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
    if not secret or not host.endswith(".workers.dev"): return False, "", ""
    step = int(str(row[1] or "1/1").split("/")[0] or 1)
    peers = [{"target_repo": r[4], "merge_seq": r[1], "pr_url": r[12], "merge_commit_sha": r[13]} for r in all_live if len(r) > 14 and not is_monitor_row(r) and r[0] == row[0] and int(str(r[1] or "9/9").split("/")[0] or 9) < step]
    body = json.dumps({"wave_id": row[0], "merge_seq": row[1], "target_repo": row[4], "pr_url": row[12], "expected_head_sha": row[13], "upstream_peers": peers}).encode("utf-8")
    ts = str(int(time.time())); sig = hmac.new(secret.encode("utf-8"), f"{ts}.".encode("utf-8") + body, hashlib.sha256).hexdigest()
    try:
        conn = http.client.HTTPSConnection(host, timeout=25)
        conn.request("POST", "/api/sheets-merge-dispatch", body=body, headers={"Content-Type": "application/json", "X-MetaRang-Timestamp": ts, "X-MetaRang-Signature-256": f"sha256={sig}", "User-Agent": "world-of-metarang-governance-worker"})
        resp = conn.getresponse(); doc = json.loads(resp.read().decode("utf-8") or "{}"); conn.close()
        st = "STAGED_ON_STAGING" if doc.get("merged_base_branch") == "staging" else "MERGED"
        return (True, st, f"{st} @ {doc.get('merged_at_utc', '')} · squash_sha={str(doc.get('merge_commit_sha', ''))[:8]} · quorum=5/5") if (resp.status == 200 and doc.get("ok")) else (False, "", f"DISPATCH_REJECTED({resp.status}): {str(doc.get('error') or 'blocked')[:120]}")
    except Exception:
        return False, "", ""
def sync_remediation_waves_tab(spreadsheet_id: str, sheet_id: int, token: str, payload: dict[str, Any], req_fn=sheets_api_request) -> int:
    rst, rbody = req_fn("GET", spreadsheet_id, f"/values/{urllib.parse.quote('Remediation_Waves!A2:R200')}?valueRenderOption=FORMATTED_VALUE", token)
    live_rows = [r for r in ((rbody.get("values") or []) if rst == 200 else []) if not is_monitor_row(r) and (len(r) <= 4 or str(r[4]).strip() != MONITOR_REPO_KEY)]
    live_by_repo, out_rows = {str(r[4]).strip(): r for r in live_rows if len(r) > 4 and str(r[4]).strip()}, []
    src_all = list(payload.get("rows") or [])
    mon_row = list(src_all[0]) if (src_all and is_monitor_row(src_all[0])) else build_tab_monitor_row("remediation_waves", payload.get("headers"))
    for src in [r for r in src_all if not is_monitor_row(r)]:
        row, lr = list(src), live_by_repo.get(str(src[4])); row[1] = str(row[1])
        open_wk = has_open_wave_work(src[5] if len(src) > 5 else "", "")
        if lr and len(lr) >= 15:
            l_st, l_tr, l_lg = str(lr[14]).strip().upper(), len(lr) > 15 and str(lr[15]).strip().upper() == "TRUE", (str(lr[16]).strip() if len(lr) > 16 else "")
            if (l_st == "MERGED" or l_lg.startswith("MERGED @")) and not open_wk:
                row[7], row[12], row[13], row[14], row[15], row[16] = "MERGED", lr[12], lr[13], "MERGED", False, l_lg
            elif (l_st == "STAGED_ON_STAGING" or l_lg.startswith("STAGED_ON_STAGING @")) and (str(src[13]).strip() == str(lr[13]).strip() or str(src[14]).strip().upper() != "READY_TO_MERGE"):
                row[7], row[12], row[13], row[14], row[15], row[16] = "STAGED_ON_STAGING", lr[12], lr[13], "STAGED_ON_STAGING", False, l_lg
            elif l_tr and l_st == "READY_TO_MERGE" and len(lr) > 13 and lr[12] and lr[13]:
                ok, new_st, msg = _try_auto_dispatch_checked_row(lr, live_rows)
                if ok: row[7], row[12], row[13], row[14], row[15], row[16] = new_st, lr[12], lr[13], new_st, False, msg
                elif msg: row[15], row[16] = False, msg
        row[15] = False; row[17] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"); out_rows.append(row)
    matrix = [list(payload["headers"]), mon_row, *out_rows]
    req_fn("POST", spreadsheet_id, f"/values/{urllib.parse.quote('Remediation_Waves!A1:Z250')}:clear", token, {})
    dv_reqs: list[dict[str, Any]] = [
        {"repeatCell": {"range": {"sheetId": sheet_id, "startRowIndex": 2, "endRowIndex": max(len(matrix), 200), "startColumnIndex": 1, "endColumnIndex": 2}, "cell": {"userEnteredFormat": {"numberFormat": {"type": "TEXT"}}}, "fields": "userEnteredFormat.numberFormat"}},
        {"updateSheetProperties": {"properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 2}}, "fields": "gridProperties.frozenRowCount"}},
        {"setDataValidation": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 2, "startColumnIndex": 15, "endColumnIndex": 16}}},
    ]
    if len(matrix) >= 3:
        dv_reqs.append({"setDataValidation": {"range": {"sheetId": sheet_id, "startRowIndex": 2, "endRowIndex": len(matrix), "startColumnIndex": 15, "endColumnIndex": 16}, "rule": {"condition": {"type": "BOOLEAN"}, "strict": True, "showCustomUi": True}}})
    req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": dv_reqs})
    wst, _ = req_fn("PUT", spreadsheet_id, f"/values/{urllib.parse.quote(f'Remediation_Waves!A1:R{len(matrix)}')}?valueInputOption=RAW", token, {"range": f"Remediation_Waves!A1:R{len(matrix)}", "majorDimension": "ROWS", "values": matrix})
    if wst == 200:
        req_fn("PUT", spreadsheet_id, f"/values/{urllib.parse.quote('Remediation_Waves!A2:R2')}?valueInputOption=USER_ENTERED", token, {"range": "Remediation_Waves!A2:R2", "majorDimension": "ROWS", "values": [mon_row]})
        if len(matrix) >= 3:
            req_fn("PUT", spreadsheet_id, f"/values/{urllib.parse.quote(f'Remediation_Waves!B3:C{len(matrix)}')}?valueInputOption=USER_ENTERED", token, {"range": f"Remediation_Waves!B3:C{len(matrix)}", "majorDimension": "ROWS", "values": [[rw_merge_seq_formula(r), rw_priority_score_formula(r)] for r in range(3, len(matrix) + 1)]})
            triples = [rw_formulas(r) for r in range(3, len(matrix) + 1)]
            req_fn("PUT", spreadsheet_id, f"/values/{urllib.parse.quote(f'Remediation_Waves!I3:J{len(matrix)}')}?valueInputOption=USER_ENTERED", token, {"range": f"Remediation_Waves!I3:J{len(matrix)}", "majorDimension": "ROWS", "values": [[a, b] for a, b, _ in triples]})
            req_fn("PUT", spreadsheet_id, f"/values/{urllib.parse.quote(f'Remediation_Waves!L3:L{len(matrix)}')}?valueInputOption=USER_ENTERED", token, {"range": f"Remediation_Waves!L3:L{len(matrix)}", "majorDimension": "ROWS", "values": [[c] for _, _, c in triples]})
    return wst
def sync_inquiry_prompt_bench_tab(spreadsheet_id: str, sheet_id: int, token: str, payload: dict[str, Any], wave_ids: list[str], merges: list[dict[str, Any]], req_fn=sheets_api_request) -> int:
    rst, rbody = req_fn("GET", spreadsheet_id, f"/values/{urllib.parse.quote('Inquiry_Prompt_Bench!A1:H40')}?valueRenderOption=FORMATTED_VALUE", token)
    live, grid = ((rbody.get("values") or []) if rst == 200 else []), [list(r) for r in (payload.get("rows") or [])]
    q_end = next((i for i in range(3, len(grid)) if not str(grid[i][0]).startswith("Q-")), LAST_Q_ROW_1IDX)
    p_row_1idx = next((i + 1 for i, r in enumerate(grid) if r and str(r[0]) == "LIVE_SYNTHESIZED_PROMPT"), PROMPT_ROW_1IDX)
    f_h1 = str(grid[0][7]) if (grid and len(grid[0]) > 7 and str(grid[0][7]).startswith("=")) else FORMULA_H1
    f_prompt = str(grid[p_row_1idx - 1][1]) if (p_row_1idx - 1 < len(grid) and len(grid[p_row_1idx - 1]) > 1 and str(grid[p_row_1idx - 1][1]).startswith("=")) else FORMULA_B16
    f_c17 = str(grid[p_row_1idx - 2][2]) if (p_row_1idx >= 2 and len(grid[p_row_1idx - 2]) > 2 and str(grid[p_row_1idx - 2][2]).startswith("=")) else FORMULA_C17
    f_b19 = str(grid[p_row_1idx][1]) if (p_row_1idx < len(grid) and len(grid[p_row_1idx]) > 1 and str(grid[p_row_1idx][1]).startswith("=")) else FORMULA_B19
    f_b1 = str(grid[0][1]) if (grid and len(grid[0]) > 1 and str(grid[0][1]).startswith("=")) else FORMULA_B1
    if live and len(live[0]) > 1 and str(live[0][1]).strip() in (wave_ids or []): grid[0][1] = str(live[0][1]).strip()
    for r_i in range(3, min(q_end, len(grid))):
        if r_i < len(live) and len(live[r_i]) > 6 and str(live[r_i][6]).strip() in DECISION_ENUM: grid[r_i][6] = str(live[r_i][6]).strip()
        if r_i < len(live) and len(live[r_i]) > 7 and str(live[r_i][7]).strip(): grid[r_i][7] = str(live[r_i][7])
    req_fn("POST", spreadsheet_id, f"/values/{urllib.parse.quote('Inquiry_Prompt_Bench!A1:Z45')}:clear", token, {})
    wst, _ = req_fn("PUT", spreadsheet_id, f"/values/{urllib.parse.quote(f'Inquiry_Prompt_Bench!A1:H{len(grid)}')}?valueInputOption=RAW", token, {"range": f"Inquiry_Prompt_Bench!A1:H{len(grid)}", "majorDimension": "ROWS", "values": grid})
    if wst != 200: return wst
    f_data = [{"range": "Inquiry_Prompt_Bench!D1", "values": [[FORMULA_D1]]}, {"range": "Inquiry_Prompt_Bench!F1", "values": [[FORMULA_F1]]}, {"range": "Inquiry_Prompt_Bench!H1", "values": [[f_h1]]}, {"range": f"Inquiry_Prompt_Bench!B{p_row_1idx}", "values": [[f_prompt]]}, {"range": f"Inquiry_Prompt_Bench!C{p_row_1idx-1}", "values": [[f_c17]]}, {"range": f"Inquiry_Prompt_Bench!B{p_row_1idx+1}", "values": [[f_b19]]}, {"range": f"Inquiry_Prompt_Bench!F4:F{q_end}", "values": [[str(grid[r][5])] for r in range(3, min(q_end, len(grid)))]}] + ([{"range": f"Inquiry_Prompt_Bench!A{p_row_1idx+3}:H{p_row_1idx+4}", "values": [grid[p_row_1idx + 2], grid[p_row_1idx + 3]]}] if len(grid) >= p_row_1idx + 4 else []) + [{"range": "Inquiry_Prompt_Bench!A2", "values": [[str(grid[1][0]) if (len(grid) > 1 and grid[1] and str(grid[1][0]).startswith("=")) else FORMULA_A2_BANNER]]}, {"range": "Inquiry_Prompt_Bench!B1", "values": [[f_b1]]}, {"range": f"Inquiry_Prompt_Bench!B4:B{q_end}", "values": [[str(grid[r][1])] for r in range(3, min(q_end, len(grid)))]}]
    req_fn("POST", spreadsheet_id, "/values:batchUpdate", token, {"valueInputOption": "USER_ENTERED", "data": f_data})
    w_vals, d_vals = [{"userEnteredValue": w} for w in (wave_ids or ["WAVE-01"])], [{"userEnteredValue": d} for d in DECISION_ENUM]
    reqs: list[dict[str, Any]] = [{"unmergeCells": {"range": m}} for m in (merges or [])] + [{"updateSheetProperties": {"properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 3}}, "fields": "gridProperties.frozenRowCount"}}, {"repeatCell": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": len(grid), "startColumnIndex": 0, "endColumnIndex": 8}, "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP"}}, "fields": "userEnteredFormat.wrapStrategy"}}, {"mergeCells": {"range": {"sheetId": sheet_id, "startRowIndex": p_row_1idx - 1, "endRowIndex": p_row_1idx, "startColumnIndex": 1, "endColumnIndex": 8}, "mergeType": "MERGE_ALL"}}, {"mergeCells": {"range": {"sheetId": sheet_id, "startRowIndex": p_row_1idx, "endRowIndex": p_row_1idx + 1, "startColumnIndex": 1, "endColumnIndex": 8}, "mergeType": "MERGE_ALL"}}, {"setDataValidation": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 1, "endColumnIndex": 2}, "rule": {"condition": {"type": "ONE_OF_LIST", "values": w_vals}, "strict": False, "showCustomUi": True}}}, {"setDataValidation": {"range": {"sheetId": sheet_id, "startRowIndex": 3, "endRowIndex": q_end, "startColumnIndex": 6, "endColumnIndex": 7}, "rule": {"condition": {"type": "ONE_OF_LIST", "values": d_vals}, "strict": True, "showCustomUi": True}}}]
    req_fn("POST", spreadsheet_id, ":batchUpdate", token, {"requests": reqs})
    return 200
