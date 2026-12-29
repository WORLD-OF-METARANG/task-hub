#!/usr/bin/env python3
"""WORLD-OF-METARANG GCP Service Account Live 17-Tab Master Sheet Sync & Visual Readback Engine (<= 260 LOC)."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib, hmac, http.client, json, os, re, sys, time, urllib.parse
from pathlib import Path
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.apps_script_client import exchange_oauth_refresh_token, parse_apps_script_oauth  # noqa: E402
from sheets_compiler.dashboard_charts import build_dashboard_visual_requests  # noqa: E402
from sheets_compiler.gcp_auth import _col_letter, build_protection_request, build_public_tab_url, build_validation_expansion_requests, extract_spreadsheet_id, mint_service_account_token, sheets_api_request  # noqa: E402
from sheets_compiler.core_algorithms_stage1 import row_primary_key  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402
from sheets_compiler.page1_hover_and_i18n import build_page1_h1_protection_requests  # noqa: E402
from sheets_compiler.remediation_waves_sync import ensure_twelve_tabs_and_order, sync_inquiry_prompt_bench_tab, sync_remediation_waves_tab  # noqa: E402
from sheets_compiler.workbook_hover_notes import build_workbook_single_batch_ux_requests  # noqa: E402

_ = build_protection_request
_CLEAR_TABS = frozenset({"Dashboard_Summary", "DAO_Prompt_Votes", "Discussions_Queue", "Repo_Registry", "Issues_Queue", "Repo_Readmes_Master", "Org_Audit_Snapshots", "Contributors_Master", "Forensic_Bugs_Tracker", "Historical_Tasks_Catalog", "Core_Algorithms_Registry", "Template_Schema", "Master_Task_Backlog", "Automations_Registry", "Execution_Failures_Ledger"})
META_FIELDS_QUERY = "?fields=sheets(properties(sheetId,title,index,gridProperties(rowCount,columnCount,hideGridlines,frozenRowCount)),protectedRanges(protectedRangeId,range,description,warningOnly,editors,unprotectedRanges),merges,charts(chartId,position,spec(hiddenDimensionStrategy)),rowGroups(range,depth,collapsed),conditionalFormats)"


def _redact_api_err(msg: Any) -> str:
    txt = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "<redacted>", str(msg or ""))
    return re.sub(r"[A-Za-z0-9_-]{25,}", "<id>", txt)[:140]


def _unlock_protections_for_sa(spreadsheet_id: str, owner_tok: str, owner_email: str, sa_email: str, live_sheets: dict[str, dict[str, Any]]) -> None:
    if not owner_tok or not sa_email:
        return
    for sh in live_sheets.values():
        for pr in sh.get("protectedRanges") or []:
            pid, users = pr.get("protectedRangeId"), list(((pr.get("editors") or {}).get("users")) or [])
            if pid is not None and not pr.get("warningOnly") and sa_email.lower() not in {str(u).lower() for u in users}:
                dedup_u = list(dict.fromkeys([u for u in [*users, owner_email, sa_email] if u]))
                sheets_api_request("POST", spreadsheet_id, ":batchUpdate", owner_tok, {"requests": [{"updateProtectedRange": {"protectedRange": {"protectedRangeId": pid, "editors": {"users": dedup_u}}, "fields": "editors.users"}}]})


def load_active_repo_slugs(contract: dict[str, Any]) -> list[str]:
    reg_path = HUB_ROOT / str(contract.get("dynamic_repo_source") or "schema/repo-registry.json")
    if not reg_path.is_file():
        return []
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    return sorted({str(r.get("name") or r.get("repo_slug") or "").strip() for r in (reg.get("repositories") or []) if isinstance(r, dict) and str(r.get("name") or r.get("repo_slug") or "").strip()})


def _post_health_alert(summary: dict[str, Any]) -> None:
    url, secret = os.environ.get("BALE_SHEETS_HEALTH_URL", "").strip(), os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
    parsed = urllib.parse.urlsplit(url)
    if not url or not secret or parsed.scheme != "https" or not parsed.netloc:
        return
    raw, ts = json.dumps(summary, ensure_ascii=False).encode("utf-8"), str(int(time.time()))
    sig = hmac.new(secret.encode("utf-8"), f"{ts}.".encode("utf-8") + raw, hashlib.sha256).hexdigest()
    try:
        conn = http.client.HTTPSConnection(parsed.netloc, timeout=15)
        conn.request("POST", parsed.path or "/api/sheets-health", body=raw, headers={"Content-Type": "application/json", "X-MetaRang-Timestamp": ts, "X-MetaRang-Signature-256": f"sha256={sig}", "User-Agent": "MetaRang-GCP-Sheets-Sync/1.4"})
        conn.getresponse().read(); conn.close()
    except Exception:
        pass


def _should_skip_unchanged(manifest_sha: str, live_sheets: dict[str, Any], contract: dict[str, Any], links_path: Path, force: bool) -> bool:
    if force or not manifest_sha or not links_path.is_file():
        return False
    expected_titles = {t["sheet_name"] for t in contract.get("tabs") or []}
    if not expected_titles.issubset(set(live_sheets.keys())):
        return False
    dash = live_sheets.get("Dashboard_Summary") or {}
    if "gridProperties" in (dash.get("properties") or {}):
        charts = dash.get("charts") or []
        cids = {int(c.get("chartId", 0)) for c in charts}
        all_show = all((c.get("spec") or {}).get("hiddenDimensionStrategy") == "SHOW_ALL" for c in charts if int(c.get("chartId", 0)) in {1001, 1002, 1003, 1004, 1005, 1006})
        if not ({1001, 1002, 1003, 1004, 1005, 1006}.issubset(cids) and all_show and any(bool(rg.get("collapsed")) for rg in (dash.get("rowGroups") or []))):
            return False
    try:
        prev = json.loads(links_path.read_text(encoding="utf-8"))
    except Exception:
        return False
    return str(prev.get("manifest_sha256") or "") == manifest_sha and int(prev.get("tab_count") or 0) == len(expected_titles)


def _readback_dashboard_geometry(spreadsheet_id: str, token: str, zc_start_row: int) -> dict[str, Any]:
    q = f"?ranges={urllib.parse.quote('Dashboard_Summary!A1:H140')}&fields=sheets(properties(title,gridProperties),charts(chartId,spec(hiddenDimensionStrategy),position),rowGroups(range,collapsed),data(rowMetadata(pixelSize,hiddenByUser),columnMetadata(pixelSize)))"
    st, doc = sheets_api_request("GET", spreadsheet_id, q, token)
    if st != 200:
        return {"readback_http": st}
    dash = next((s for s in (doc.get("sheets") or []) if (s.get("properties") or {}).get("title") == "Dashboard_Summary"), {})
    grid_data = (dash.get("data") or [{}])[0]
    col_meta, row_meta = (grid_data.get("columnMetadata") or []), (grid_data.get("rowMetadata") or [])
    rows_121_130_hidden = [bool((row_meta[i] if i < len(row_meta) else {}).get("hiddenByUser", False)) for i in range(120, 130)]
    show_all = [int(c.get("chartId", 0)) for c in (dash.get("charts") or []) if (c.get("spec") or {}).get("hiddenDimensionStrategy") == "SHOW_ALL"]
    return {"readback_http": 200, "hide_gridlines": bool(((dash.get("properties") or {}).get("gridProperties") or {}).get("hideGridlines")), "col_widths_a_to_h_px": [int(c.get("pixelSize", 0)) for c in col_meta[:8]], "zone_c_canvas_row_heights_px": [int(r.get("pixelSize", 0)) for r in row_meta[zc_start_row : zc_start_row + 21]], "rows_121_130_any_hidden_by_user": any(rows_121_130_hidden), "charts_show_all_ids": sorted(show_all), "charts_show_all_count": len(show_all)}


def run_live_gcp_sync(dry_run: bool = False, force: bool = False) -> dict[str, Any]:
    contract = json.loads((HUB_ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8"))
    manifest = json.loads((HUB_ROOT / contract["manifest_path"]).read_text(encoding="utf-8"))
    manifest_sha = str(manifest.get("manifest_sha256") or "")
    public_url, sa_raw = os.environ.get("MASTER_SHEET_PUBLIC_URL", "").strip(), os.environ.get("GCP_SHEETS_SA_KEY_JSON", "").strip()
    owner_email = os.environ.get("SHEETS_OWNER_EMAIL") or contract["security_policy"]["default_owner_email"]
    active_slugs = load_active_repo_slugs(contract)
    if dry_run:
        return {"ok": True, "dry_run": True, "force": force, "tab_count": len(contract["tabs"]), "active_repo_slugs": len(active_slugs), "manifest_sha256": manifest_sha}
    if not public_url or not sa_raw:
        raise RuntimeError("MASTER_SHEET_PUBLIC_URL and GCP_SHEETS_SA_KEY_JSON must be configured.")
    sa_key = json.loads(sa_raw)
    sa_email, spreadsheet_id, token, owner_tok = str(sa_key.get("client_email") or "").strip(), extract_spreadsheet_id(public_url), mint_service_account_token(sa_key), ""
    if raw_oauth := os.environ.get("GCP_APPS_SCRIPT_OAUTH_JSON", "").strip():
        try:
            _, owner_tok, _, _ = exchange_oauth_refresh_token(parse_apps_script_oauth(raw_oauth))
        except Exception:
            owner_tok = ""
    st, meta = sheets_api_request("GET", spreadsheet_id, META_FIELDS_QUERY, token)
    if st != 200:
        raise RuntimeError(f"Failed inspecting spreadsheet metadata: HTTP {st}")
    live_sheets: dict[str, dict[str, Any]] = {s["properties"]["title"]: s for s in (meta.get("sheets") or [])}
    _unlock_protections_for_sa(spreadsheet_id, owner_tok, owner_email, sa_email, live_sheets)
    links_path = HUB_ROOT / contract["public_links_path"]
    if _should_skip_unchanged(manifest_sha, live_sheets, contract, links_path, force=force):
        return {"ok": True, "status": "SKIPPED_UNCHANGED", "skipped": True, "source": "gcp-service-account-sync", "manifest_sha": manifest_sha, "total_tabs": len(contract["tabs"]), "ok_tabs": len(contract["tabs"]), "failed_tabs": [], "public_tab_links_path": contract["public_links_path"]}
    created_titles = ensure_twelve_tabs_and_order(spreadsheet_id, owner_tok or token, contract, live_sheets, [owner_email, sa_email])
    waves_payload = json.loads((HUB_ROOT / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8"))
    wave_ids = sorted({str(r[0]) for r in (waves_payload.get("rows") or []) if r and r[0]})
    tab_statuses, failed_tabs, public_links, tab_dims, inq_rows = [], [], {}, {}, []
    dashboard_visuals: dict[str, Any] = {"charts_synced": 0, "tier2_collapsed": False}
    for tab_spec in contract["tabs"]:
        title, tid = tab_spec["sheet_name"], tab_spec["tab_id"]
        payload, created = json.loads((HUB_ROOT / tab_spec["data_path"]).read_text(encoding="utf-8")), (title in created_titles)
        if title not in live_sheets:
            failed_tabs.append({"tab": title, "code": "404", "error": "Sheet creation failed"})
            tab_statuses.append({"tab": title, "status": "CREATE_FAILED", "error": "Sheet missing"})
            continue
        sheet_meta = live_sheets[title]
        sheet_id = int(sheet_meta["properties"]["sheetId"])
        public_links[title] = {"tab_order": tab_spec["tab_order"], "tab_id": tid, "sheet_id": sheet_id, "gid": sheet_id, "public_url": build_public_tab_url(public_url, sheet_id)}
        err_detail = ""
        if tid == "remediation_waves":
            wst, rows_n, cols_n = sync_remediation_waves_tab(spreadsheet_id, sheet_id, token, payload), len(payload.get("rows") or []), len(payload.get("headers") or [])
        elif tid == "inquiry_prompt_bench":
            inq_rows = list(payload.get("rows") or [])
            wst, rows_n, cols_n = sync_inquiry_prompt_bench_tab(spreadsheet_id, sheet_id, token, payload, wave_ids, sheet_meta.get("merges") or []), len(inq_rows), len(payload.get("headers") or [])
        else:
            rst, rbody = sheets_api_request("GET", spreadsheet_id, f"/values/{urllib.parse.quote(chr(39) + title + chr(39) + '!A1:ZZ')}?valueRenderOption=FORMULA", token)
            live_rows = rbody.get("values") or [] if rst == 200 else []
            eff_spec = {**tab_spec, "strategy": "TWO_TIER_DASHBOARD_V3"} if tid == "dashboard_summary" else tab_spec
            matrix = compute_tab_matrix(eff_spec, payload, live_rows, sheet_meta.get("merges") or [], active_repo_count=len(active_slugs))
            if tid != "dashboard_summary" and len(matrix) > 2:
                hdrs_m = [str(x).strip() for x in matrix[0]]
                kc_i, seen_mk, dedup_body = (hdrs_m.index(tab_spec["key_column"]) if tab_spec.get("key_column") in hdrs_m else 0), set(), []
                for mr in matrix[2:]:
                    mkv = row_primary_key(tid, kc_i, mr)
                    if not mkv and any(str(x).strip() for x in mr): dedup_body.append(mr)
                    elif mkv and mkv not in seen_mk: seen_mk.add(mkv); dedup_body.append(mr)
                matrix = [matrix[0], matrix[1], *dedup_body]
            gp = sheet_meta["properties"].get("gridProperties") or {}
            need_r = max(len(matrix) + 5, int(gp.get("rowCount", 0)), 260 if title == "Dashboard_Summary" else 0)
            need_c = max(max((len(r) for r in matrix), default=1), int(gp.get("columnCount", 0)))
            val_reqs = build_validation_expansion_requests(tab_spec, sheet_id, matrix[0] if matrix else (payload.get("headers") or []), len(matrix), active_slugs)
            reqs: list[dict[str, Any]] = []
            if need_r > int(gp.get("rowCount", 0)) or need_c > int(gp.get("columnCount", 0)):
                reqs.append({"updateSheetProperties": {"properties": {"sheetId": sheet_id, "gridProperties": {"rowCount": need_r, "columnCount": need_c}}, "fields": "gridProperties(rowCount,columnCount)"}})
            if title == "Master_Task_Backlog":
                reqs.append({"repeatCell": {"range": {"sheetId": sheet_id, "startRowIndex": 2, "endRowIndex": need_r, "startColumnIndex": 9, "endColumnIndex": 20}, "cell": {}, "fields": "userEnteredFormat.numberFormat"}})
            reqs.extend(val_reqs)
            if reqs:
                bst, _ = sheets_api_request("POST", spreadsheet_id, ":batchUpdate", token, {"requests": reqs})
                if bst != 200 and owner_tok:
                    sheets_api_request("POST", spreadsheet_id, ":batchUpdate", owner_tok, {"requests": reqs})
            clr_rng = urllib.parse.quote(f"'{title}'!A1:{_col_letter(need_c)}{need_r}")
            if title in _CLEAR_TABS:
                cst, _ = sheets_api_request("POST", spreadsheet_id, f"/values/{clr_rng}:clear", token, {})
                if cst != 200 and owner_tok:
                    sheets_api_request("POST", spreadsheet_id, f"/values/{clr_rng}:clear", owner_tok, {})
            cols_n = max((len(r) for r in matrix), default=1)
            end_col = _col_letter(cols_n)
            write_rng = urllib.parse.quote(f"'{title}'!A1:{end_col}{len(matrix)}")
            safe_vals = [[f"'{c}" if isinstance(c, str) and (c.startswith(("+", "@")) or (c.startswith("-") and not re.match(r"^-\d+(?:\.\d+)?$", c))) else c for c in r] for r in matrix]
            put_body = {"range": f"'{title}'!A1:{end_col}{len(matrix)}", "majorDimension": "ROWS", "values": safe_vals}
            wst, wbody = sheets_api_request("PUT", spreadsheet_id, f"/values/{write_rng}?valueInputOption=USER_ENTERED", token, put_body)
            if wst == 400:
                eff_tok = owner_tok or token
                dv_clear = [{"setDataValidation": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": need_r, "startColumnIndex": 0, "endColumnIndex": need_c}}}, *val_reqs]
                sheets_api_request("POST", spreadsheet_id, ":batchUpdate", eff_tok, {"requests": dv_clear})
                if title in _CLEAR_TABS:
                    sheets_api_request("POST", spreadsheet_id, f"/values/{clr_rng}:clear", eff_tok, {})
                wst, wbody = sheets_api_request("PUT", spreadsheet_id, f"/values/{write_rng}?valueInputOption=USER_ENTERED", eff_tok, put_body)
            if wst == 200 and need_r > len(matrix):
                tail_rng = urllib.parse.quote(f"'{title}'!A{len(matrix)+1}:{_col_letter(max(need_c, cols_n))}{need_r}")
                sheets_api_request("POST", spreadsheet_id, f"/values/{tail_rng}:clear", owner_tok or token, {})
            if wst != 200:
                err_detail = _redact_api_err(((wbody.get("error") or {}).get("message")) or f"HTTP {wst}")
            rows_n = len(matrix) - 1
            if wst == 200 and title == "Dashboard_Summary":
                if p_reqs := build_page1_h1_protection_requests(sheet_id, sheet_meta):
                    pst, _ = sheets_api_request("POST", spreadsheet_id, ":batchUpdate", owner_tok or token, {"requests": p_reqs})
                    if pst != 200 and owner_tok:
                        sheets_api_request("POST", spreadsheet_id, ":batchUpdate", token, {"requests": p_reqs})
                zc_start_row = next((i + 1 for i, r in enumerate(matrix) if r and str(r[0]) == "ZONE_C_EMBEDDED_CHARTS_DECK"), 41)
                vst, vbody = sheets_api_request("POST", spreadsheet_id, ":batchUpdate", token, {"requests": build_dashboard_visual_requests(sheet_id, matrix, sheet_meta)})
                if vst != 200:
                    msg = _redact_api_err((vbody.get("error") or {}).get("message") or f"HTTP {vst}")
                    failed_tabs.append({"tab": f"{title}:Charts", "code": str(vst), "error": msg})
                    tab_statuses.append({"tab": title, "created": created, "status": f"VISUALS_ERROR_{vst}", "error": msg})
                    continue
                dashboard_visuals = {"charts_synced": 6, "chart_ids": [1001, 1002, 1003, 1004, 1005, 1006], "tier2_collapsed": True, **_readback_dashboard_geometry(spreadsheet_id, token, zc_start_row)}
        if os.environ.get("GITHUB_ACTIONS") == "true":
            time.sleep(0.4)
        if wst == 200:
            tab_dims[title] = (rows_n + (0 if tid == "inquiry_prompt_bench" else 1), 8 if tid == "dashboard_summary" else cols_n)
            tab_statuses.append({"tab": title, "created": created, "rows": rows_n, "cols": cols_n, "status": "SYNCED"})
        else:
            failed_tabs.append({"tab": title, "code": str(wst), "error": err_detail or f"HTTP {wst}"})
            tab_statuses.append({"tab": title, "created": created, "status": f"ERROR_{wst}"})
    mst2, meta2 = sheets_api_request("GET", spreadsheet_id, META_FIELDS_QUERY, token)
    fresh_sheets = {s["properties"]["title"]: s for s in (meta2.get("sheets") or [])} if mst2 == 200 else live_sheets
    if ux_reqs := build_workbook_single_batch_ux_requests(contract, fresh_sheets, tab_dims, inquiry_rows=inq_rows):
        ust, ubody = sheets_api_request("POST", spreadsheet_id, ":batchUpdate", token, {"requests": ux_reqs})
        if ust != 200 and owner_tok:
            ust, ubody = sheets_api_request("POST", spreadsheet_id, ":batchUpdate", owner_tok, {"requests": ux_reqs})
        if ust != 200:
            failed_tabs.append({"tab": "Workbook_UX_Notes", "code": str(ust), "error": _redact_api_err((ubody.get("error") or {}).get("message") or f"HTTP {ust}")})
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    links_path.parent.mkdir(parents=True, exist_ok=True)
    links_path.write_text(json.dumps({"schema_version": "1.4.0", "generated_at_utc": now_iso, "manifest_sha256": manifest_sha, "tab_count": len(public_links), "tabs": public_links}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    summary = {"ok": len(failed_tabs) == 0, "status": "OK" if not failed_tabs else "DEGRADED", "source": "gcp-service-account-sync", "manifest_sha": manifest_sha, "total_tabs": len(contract["tabs"]), "ok_tabs": sum(1 for t in tab_statuses if t["status"] == "SYNCED"), "failed_tabs": failed_tabs, "dashboard_visuals": dashboard_visuals, "tabs": tab_statuses, "public_tab_links_path": contract["public_links_path"]}
    if failed_tabs:
        _post_health_alert(summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Push compiled 17-tab Master Sheet manifest via GCP Service Account.")
    parser.add_argument("--dry-run", action="store_true"); parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    summary = run_live_gcp_sync(dry_run=args.dry_run, force=args.force)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
