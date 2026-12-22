#!/usr/bin/env python3
"""
WORLD-OF-METARANG GCP Service Account Live 10-Tab Master Sheet Sync Engine (<= 220 LOC).
Resolves target spreadsheet from MASTER_SHEET_PUBLIC_URL & authenticates via GCP_SHEETS_SA_KEY_JSON.
Preserves P2:U social links, =... formulas, [merged] cells, gracefully handles HTTP 403 legacy
owner-only protections per-tab, and writes public #gid deep-links to ledger/sheets/public-tab-links.json.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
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

from sheets_compiler.gcp_auth import (  # noqa: E402
    build_public_tab_url,
    extract_spreadsheet_id,
    mint_service_account_token,
    sheets_api_request,
)
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402


def _col_letter(n: int) -> str:
    res = ""
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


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
            "User-Agent": "MetaRang-GCP-Sheets-Sync/1.0",
        },
    )
    try:
        urllib.request.urlopen(req, timeout=15).read()
    except Exception:
        pass


def run_live_gcp_sync(dry_run: bool = False) -> dict[str, Any]:
    contract = json.loads((HUB_ROOT / "schema" / "master-sheet-contract.json").read_text(encoding="utf-8"))
    manifest = json.loads((HUB_ROOT / contract["manifest_path"]).read_text(encoding="utf-8"))
    public_url = os.environ.get("MASTER_SHEET_PUBLIC_URL", "").strip()
    sa_raw = os.environ.get("GCP_SHEETS_SA_KEY_JSON", "").strip()
    owner_email = os.environ.get("SHEETS_OWNER_EMAIL") or contract["security_policy"]["default_owner_email"]

    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "tab_count": len(contract["tabs"]),
            "manifest_sha256": manifest.get("manifest_sha256"),
        }
    if not public_url or not sa_raw:
        raise RuntimeError("MASTER_SHEET_PUBLIC_URL and GCP_SHEETS_SA_KEY_JSON must be configured.")

    sa_key = json.loads(sa_raw)
    sa_email = str(sa_key.get("client_email") or "").strip()
    spreadsheet_id = extract_spreadsheet_id(public_url)
    token = mint_service_account_token(sa_key)

    st, meta = sheets_api_request("GET", spreadsheet_id, "?fields=sheets(properties(sheetId,title,gridProperties),merges)", token)
    if st != 200:
        raise RuntimeError(f"Failed inspecting spreadsheet metadata: HTTP {st} {meta}")

    live_sheets: dict[str, dict[str, Any]] = {
        s["properties"]["title"]: s for s in (meta.get("sheets") or [])
    }

    tab_statuses: list[dict[str, Any]] = []
    failed_tabs: list[dict[str, Any]] = []
    public_links: dict[str, dict[str, Any]] = {}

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
            prot_req = {"requests": [{"addProtectedRange": {"protectedRange": {
                "range": {"sheetId": new_props["sheetId"]},
                "description": f"WORLD-OF-METARANG Dual-Whitelist Lock [{title}]",
                "warningOnly": False,
                "editors": {"users": [e for e in (owner_email, sa_email) if e]},
            }}}]}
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
        matrix = compute_tab_matrix(tab_spec, payload, live_rows, sheet_meta.get("merges") or [])

        gp = sheet_meta["properties"].get("gridProperties") or {}
        need_rows = max(len(matrix) + 5, int(gp.get("rowCount", 0)))
        need_cols = max((max((len(r) for r in matrix), default=1)), int(gp.get("columnCount", 0)))
        if need_rows > int(gp.get("rowCount", 0)) or need_cols > int(gp.get("columnCount", 0)):
            sheets_api_request("POST", spreadsheet_id, ":batchUpdate", token, {"requests": [{"updateSheetProperties": {
                "properties": {"sheetId": sheet_id, "gridProperties": {"rowCount": need_rows, "columnCount": need_cols}},
                "fields": "gridProperties(rowCount,columnCount)",
            }}]})

        end_col = _col_letter(max((len(r) for r in matrix), default=1))
        write_rng = urllib.parse.quote(f"'{title}'!A1:{end_col}{len(matrix)}")
        wst, wbody = sheets_api_request(
            "PUT", spreadsheet_id, f"/values/{write_rng}?valueInputOption=USER_ENTERED",
            token, {"range": f"'{title}'!A1:{end_col}{len(matrix)}", "majorDimension": "ROWS", "values": matrix},
        )
        if wst == 200:
            tab_statuses.append({"tab": title, "sheet_id": sheet_id, "created": created, "rows": len(matrix) - 1, "status": "SYNCED"})
        elif wst == 403:
            msg = str((wbody.get("error") or {}).get("message") or "HTTP 403 protected range")
            failed_tabs.append({"tab": title, "code": "403", "error": f"Legacy owner-only protection ({msg[:120]})"})
            tab_statuses.append({"tab": title, "sheet_id": sheet_id, "created": created, "status": "PROTECTED_OWNER_ONLY_403", "error": msg[:180]})
        else:
            msg = str((wbody.get("error") or {}).get("message") or f"HTTP {wst}")
            failed_tabs.append({"tab": title, "code": str(wst), "error": msg[:160]})
            tab_statuses.append({"tab": title, "sheet_id": sheet_id, "created": created, "status": f"ERROR_{wst}", "error": msg[:180]})

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    links_doc = {
        "schema_version": "1.0.0",
        "generated_at_utc": now_iso,
        "manifest_sha256": manifest.get("manifest_sha256"),
        "tab_count": len(public_links),
        "tabs": public_links,
    }
    links_path = HUB_ROOT / contract["public_links_path"]
    links_path.parent.mkdir(parents=True, exist_ok=True)
    links_path.write_text(json.dumps(links_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    summary = {
        "ok": len(failed_tabs) == 0,
        "status": "OK" if not failed_tabs else "DEGRADED",
        "source": "gcp-service-account-sync",
        "manifest_sha": manifest.get("manifest_sha256"),
        "total_tabs": len(contract["tabs"]),
        "ok_tabs": sum(1 for t in tab_statuses if t["status"] == "SYNCED"),
        "failed_tabs": failed_tabs,
        "tabs": tab_statuses,
        "public_tab_links_path": contract["public_links_path"],
    }
    if failed_tabs:
        _post_health_alert(summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Push compiled 10-tab Master Sheet manifest via GCP Service Account.")
    parser.add_argument("--dry-run", action="store_true", help="Validate contract & manifest without contacting Google API")
    args = parser.parse_args()
    summary = run_live_gcp_sync(dry_run=args.dry_run)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
