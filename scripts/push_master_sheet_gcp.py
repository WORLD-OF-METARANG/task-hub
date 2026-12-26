#!/usr/bin/env python3
"""
WORLD-OF-METARANG GCP Service Account Live 10-Tab Master Sheet Sync Engine (<= 300 LOC).
Resolves target spreadsheet from MASTER_SHEET_PUBLIC_URL & authenticates via GCP_SHEETS_SA_KEY_JSON.
Supports manifest SHA-256 skip check (unless --force), SOCIAL_6COL_EXCEPTION unprotectedRanges (P2:U),
expand_validation_cols dynamic ONE_OF_LIST dropdowns from repo-registry.json, formula/merge preservation,
and public #gid deep-link persistence to ledger/sheets/public-tab-links.json.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.dashboard_charts import build_dashboard_visual_requests  # noqa: E402
from sheets_compiler.gcp_auth import (  # noqa: E402
    _col_letter,
    build_protection_request,
    build_public_tab_url,
    build_validation_expansion_requests,
    extract_spreadsheet_id,
    mint_service_account_token,
    parse_a1_unprotected_range,
    sheets_api_request,
)
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402


def load_active_repo_slugs(contract: dict[str, Any]) -> list[str]:
    reg_path = HUB_ROOT / str(contract.get("dynamic_repo_source") or "schema/repo-registry.json")
    if not reg_path.is_file():
        return []
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    return sorted({
        str(r.get("name") or r.get("repo_slug") or "").strip()
        for r in (reg.get("repositories") or [])
        if isinstance(r, dict) and str(r.get("name") or r.get("repo_slug") or "").strip()
    })


def _post_health_alert(summary: dict[str, Any]) -> None:
    url = os.environ.get("BALE_SHEETS_HEALTH_URL", "").strip()
    secret = os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
    if not url or not secret:
        return
    raw = json.dumps(summary, ensure_ascii=False).encode("utf-8")
    ts = str(int(time.time()))
    sig = hmac.new(secret.encode("utf-8"), f"{ts}.".encode("utf-8") + raw, hashlib.sha256).hexdigest()
    req = urllib.request.Request(
        url, data=raw, method="POST",
        headers={
            "Content-Type": "application/json",
            "X-MetaRang-Timestamp": ts,
            "X-MetaRang-Signature-256": f"sha256={sig}",
            "User-Agent": "MetaRang-GCP-Sheets-Sync/1.1",
        },
    )
    try:
        urllib.request.urlopen(req, timeout=15).read()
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
        cids = {int(c.get("chartId", 0)) for c in (dash.get("charts") or [])}
        has_collapsed = any(bool(rg.get("collapsed")) for rg in (dash.get("rowGroups") or []))
        if not ({1001, 1002, 1003, 1004, 1005, 1006}.issubset(cids) and has_collapsed):
            return False
    try:
        prev = json.loads(links_path.read_text(encoding="utf-8"))
    except Exception:
        return False
    return str(prev.get("manifest_sha256") or "") == manifest_sha and int(prev.get("tab_count") or 0) == len(expected_titles)


def run_live_gcp_sync(dry_run: bool = False, force: bool = False) -> dict[str, Any]:
    contract = json.loads((HUB_ROOT / "schema" / "master-sheet-contract.json").read_text(encoding="utf-8"))
    manifest = json.loads((HUB_ROOT / contract["manifest_path"]).read_text(encoding="utf-8"))
    manifest_sha = str(manifest.get("manifest_sha256") or "")
    public_url = os.environ.get("MASTER_SHEET_PUBLIC_URL", "").strip()
    sa_raw = os.environ.get("GCP_SHEETS_SA_KEY_JSON", "").strip()
    owner_email = os.environ.get("SHEETS_OWNER_EMAIL") or contract["security_policy"]["default_owner_email"]
    active_slugs = load_active_repo_slugs(contract)

    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "force": force,
            "tab_count": len(contract["tabs"]),
            "active_repo_slugs": len(active_slugs),
            "manifest_sha256": manifest_sha,
        }
    if not public_url or not sa_raw:
        raise RuntimeError("MASTER_SHEET_PUBLIC_URL and GCP_SHEETS_SA_KEY_JSON must be configured.")

    sa_key = json.loads(sa_raw)
    sa_email = str(sa_key.get("client_email") or "").strip()
    spreadsheet_id = extract_spreadsheet_id(public_url)
    token = mint_service_account_token(sa_key)

    meta_q = "?fields=sheets(properties(sheetId,title,gridProperties),merges,charts(chartId,position),rowGroups(range,depth,collapsed),conditionalFormats)"
    st, meta = sheets_api_request("GET", spreadsheet_id, meta_q, token)
    if st != 200:
        raise RuntimeError(f"Failed inspecting spreadsheet metadata: HTTP {st} {meta}")

    live_sheets: dict[str, dict[str, Any]] = {s["properties"]["title"]: s for s in (meta.get("sheets") or [])}
    links_path = HUB_ROOT / contract["public_links_path"]

    if _should_skip_unchanged(manifest_sha, live_sheets, contract, links_path, force=force):
        return {
            "ok": True,
            "status": "SKIPPED_UNCHANGED",
            "skipped": True,
            "source": "gcp-service-account-sync",
            "manifest_sha": manifest_sha,
            "total_tabs": len(contract["tabs"]),
            "ok_tabs": len(contract["tabs"]),
            "failed_tabs": [],
            "public_tab_links_path": contract["public_links_path"],
        }

    tab_statuses: list[dict[str, Any]] = []
    failed_tabs: list[dict[str, Any]] = []
    public_links: dict[str, dict[str, Any]] = {}
    dashboard_visuals: dict[str, Any] = {"charts_synced": 0, "tier2_collapsed": False}

    for tab_spec in contract["tabs"]:
        title = tab_spec["sheet_name"]
        payload = json.loads((HUB_ROOT / tab_spec["data_path"]).read_text(encoding="utf-8"))
        created = False

        if title not in live_sheets:
            add_req = {"requests": [{"addSheet": {"properties": {
                "title": title,
                "gridProperties": {"rowCount": max(len(payload["rows"]) + 20, 50), "columnCount": max(len(payload["headers"]), 12)},
            }}}]}
            cst, cbody = sheets_api_request("POST", spreadsheet_id, ":batchUpdate", token, add_req)
            if cst != 200:
                err_msg = str((cbody.get("error") or {}).get("message") or f"HTTP {cst}")
                failed_tabs.append({"tab": title, "code": str(cst), "error": err_msg})
                tab_statuses.append({"tab": title, "status": f"CREATE_FAILED_{cst}", "error": err_msg})
                continue
            new_props = cbody["replies"][0]["addSheet"]["properties"]
            live_sheets[title] = {"properties": new_props, "merges": []}
            created = True
            prot_req = {"requests": [build_protection_request(tab_spec, int(new_props["sheetId"]), [owner_email, sa_email])]}
            sheets_api_request("POST", spreadsheet_id, ":batchUpdate", token, prot_req)

        sheet_meta = live_sheets[title]
        sheet_id = int(sheet_meta["properties"]["sheetId"])
        public_links[title] = {
            "tab_order": tab_spec["tab_order"],
            "tab_id": tab_spec["tab_id"],
            "sheet_id": sheet_id,
            "gid": sheet_id,
            "public_url": build_public_tab_url(public_url, sheet_id),
        }

        rng_q = urllib.parse.quote(f"'{title}'!A1:ZZ")
        rst, rbody = sheets_api_request("GET", spreadsheet_id, f"/values/{rng_q}?valueRenderOption=FORMULA", token)
        live_rows = rbody.get("values") or [] if rst == 200 else []
        eff_spec = {**tab_spec, "strategy": "TWO_TIER_DASHBOARD_V3"} if tab_spec["tab_id"] == "dashboard_summary" else tab_spec
        matrix = compute_tab_matrix(eff_spec, payload, live_rows, sheet_meta.get("merges") or [])

        gp = sheet_meta["properties"].get("gridProperties") or {}
        need_rows = max(len(matrix) + 5, int(gp.get("rowCount", 0)))
        need_cols = max((max((len(r) for r in matrix), default=1)), int(gp.get("columnCount", 0)))
        batch_reqs: list[dict[str, Any]] = []
        if need_rows > int(gp.get("rowCount", 0)) or need_cols > int(gp.get("columnCount", 0)):
            batch_reqs.append({"updateSheetProperties": {
                "properties": {"sheetId": sheet_id, "gridProperties": {"rowCount": need_rows, "columnCount": need_cols}},
                "fields": "gridProperties(rowCount,columnCount)",
            }})
        batch_reqs.extend(build_validation_expansion_requests(tab_spec, sheet_id, payload.get("headers") or [], len(matrix), active_slugs))
        if batch_reqs:
            sheets_api_request("POST", spreadsheet_id, ":batchUpdate", token, {"requests": batch_reqs})

        if title == "Dashboard_Summary" and len(live_rows) > len(matrix):
            clr_q = urllib.parse.quote(f"'{title}'!A{len(matrix)+1}:ZZ{len(live_rows)+5}")
            sheets_api_request("POST", spreadsheet_id, f"/values/{clr_q}:clear", token, {})

        end_col = _col_letter(max((len(r) for r in matrix), default=1))
        write_rng = urllib.parse.quote(f"'{title}'!A1:{end_col}{len(matrix)}")
        wst, wbody = sheets_api_request(
            "PUT", spreadsheet_id, f"/values/{write_rng}?valueInputOption=USER_ENTERED",
            token, {"range": f"'{title}'!A1:{end_col}{len(matrix)}", "majorDimension": "ROWS", "values": matrix},
        )
        if wst == 200:
            if title == "Dashboard_Summary":
                vis_reqs = build_dashboard_visual_requests(sheet_id, matrix, sheet_meta)
                vst, vbody = sheets_api_request("POST", spreadsheet_id, ":batchUpdate", token, {"requests": vis_reqs})
                if vst != 200:
                    msg = str((vbody.get("error") or {}).get("message") or f"HTTP {vst}")
                    failed_tabs.append({"tab": f"{title}:Charts", "code": str(vst), "error": msg[:160]})
                    tab_statuses.append({"tab": title, "sheet_id": sheet_id, "created": created, "status": f"VISUALS_ERROR_{vst}", "error": msg[:180]})
                    continue
                dashboard_visuals = {"charts_synced": 6, "chart_ids": [1001, 1002, 1003, 1004, 1005, 1006], "tier2_collapsed": True}
            tab_statuses.append({"tab": title, "sheet_id": sheet_id, "created": created, "rows": len(matrix) - 1, "status": "SYNCED"})
        elif wst == 403:
            msg = str((wbody.get("error") or {}).get("message") or "HTTP 403 protected range")
            rng_label = f"'{title}'!A1:{end_col}{len(matrix)}"
            failed_tabs.append({"tab": title, "range": rng_label, "service_account_email": sa_email, "code": "403", "error": f"Legacy owner-only protection ({msg[:120]})"})
            tab_statuses.append({"tab": title, "sheet_id": sheet_id, "range": rng_label, "created": created, "status": "PROTECTED_OWNER_ONLY_403", "error": msg[:180]})
        else:
            msg = str((wbody.get("error") or {}).get("message") or f"HTTP {wst}")
            failed_tabs.append({"tab": title, "code": str(wst), "error": msg[:160]})
            tab_statuses.append({"tab": title, "sheet_id": sheet_id, "created": created, "status": f"ERROR_{wst}", "error": msg[:180]})

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    links_doc = {
        "schema_version": "1.0.0",
        "generated_at_utc": now_iso,
        "manifest_sha256": manifest_sha,
        "tab_count": len(public_links),
        "tabs": public_links,
    }
    links_path.parent.mkdir(parents=True, exist_ok=True)
    links_path.write_text(json.dumps(links_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    summary = {
        "ok": len(failed_tabs) == 0,
        "status": "OK" if not failed_tabs else "DEGRADED",
        "source": "gcp-service-account-sync",
        "service_account_email": sa_email,
        "manifest_sha": manifest_sha,
        "total_tabs": len(contract["tabs"]),
        "ok_tabs": sum(1 for t in tab_statuses if t["status"] == "SYNCED"),
        "failed_tabs": failed_tabs,
        "dashboard_visuals": dashboard_visuals,
        "tabs": tab_statuses,
        "public_tab_links_path": contract["public_links_path"],
    }
    if failed_tabs:
        _post_health_alert(summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Push compiled 10-tab Master Sheet manifest via GCP Service Account.")
    parser.add_argument("--dry-run", action="store_true", help="Validate contract & manifest without contacting Google API")
    parser.add_argument("--force", action="store_true", help="Force full-tab rewrite even when manifest SHA-256 is unchanged")
    args = parser.parse_args()
    summary = run_live_gcp_sync(dry_run=args.dry_run, force=args.force)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
