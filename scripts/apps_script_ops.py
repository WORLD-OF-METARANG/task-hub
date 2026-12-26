#!/usr/bin/env python3
"""HB-03-Safe Content-Addressed Apps Script .gs Sync, Bootstrap & GAS-ERR-* Collector (<= 105 LOC)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.apps_script_client import (  # noqa: E402
    build_apps_script_bundle, exchange_oauth_refresh_token, fetch_gas_error_incidents,
    parse_apps_script_oauth, push_and_run_bootstrap, resolve_or_create_bound_script,
)
from sheets_compiler.gcp_auth import extract_spreadsheet_id  # noqa: E402

DEFAULT_WORKER_URL = "https://world-of-metarang-governance-worker.qzparadisehossein.workers.dev"


def _persist_content_addressed_health(health_path: Path, bundle_sha: str, module_stems: list[str], incidents: list[dict[str, str]]) -> bool:
    sorted_inc = sorted(incidents, key=lambda x: str(x.get("incident_id") or ""))
    prev = json.loads(health_path.read_text(encoding="utf-8")) if health_path.is_file() else {}
    if prev.get("code_bundle_sha256") == bundle_sha and prev.get("open_incidents") == sorted_inc and prev.get("module_stems") == module_stems:
        return False
    doc = {"schema_version": "1.0.0", "code_bundle_sha256": bundle_sha, "module_count": len(module_stems), "module_stems": module_stems, "open_incidents": sorted_inc}
    doc["content_sha256"] = hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    health_path.parent.mkdir(parents=True, exist_ok=True)
    health_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return True


def run_apps_script_ops(sync_gs: bool = False, bootstrap: bool = False, collect_logs: bool = True, dry_run: bool = False) -> dict[str, Any]:
    health_path = HUB_ROOT / "ledger/apps_script_health.json"
    files, bundle_sha = build_apps_script_bundle(HUB_ROOT / "scripts/sheets-modules")
    stems = [f["name"] for f in files if f["type"] == "SERVER_JS"]
    prev_inc = (json.loads(health_path.read_text(encoding="utf-8")).get("open_incidents") or []) if health_path.is_file() else []
    raw_oauth = os.environ.get("GCP_APPS_SCRIPT_OAUTH_JSON", "").strip()
    if dry_run or not raw_oauth:
        wrote = False if dry_run else _persist_content_addressed_health(health_path, bundle_sha, stems, prev_inc)
        return {"ok": True, "mode": "DRY_RUN" if dry_run else "OFFLINE_NO_OAUTH", "code_bundle_sha256": bundle_sha, "module_stems": stems, "health_rewritten": wrote, "open_incidents_count": len(prev_inc)}
    try:
        cfg = parse_apps_script_oauth(raw_oauth)
    except Exception:
        wrote = _persist_content_addressed_health(health_path, bundle_sha, stems, prev_inc)
        return {"ok": True, "mode": "FAULT_ISOLATED_INVALID_OAUTH_JSON", "code_bundle_sha256": bundle_sha, "module_stems": stems, "health_rewritten": wrote}
    tok_st, token, scopes, tok_err = exchange_oauth_refresh_token(cfg)
    if not token:
        wrote = _persist_content_addressed_health(health_path, bundle_sha, stems, prev_inc)
        return {"ok": True, "mode": "FAULT_ISOLATED_TOKEN_ERROR", "token_http": tok_st, "token_status": tok_err, "code_bundle_sha256": bundle_sha, "health_rewritten": wrote}
    pub_url = os.environ.get("MASTER_SHEET_PUBLIC_URL", "").strip()
    try:
        sheet_id = extract_spreadsheet_id(pub_url) if pub_url else ""
    except ValueError:
        sheet_id = ""
    hmac_sec = os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
    worker_url = os.environ.get("WORKER_MERGE_BASE_URL", DEFAULT_WORKER_URL).strip()
    sync_report: dict[str, Any] = {"push_status": "SKIPPED", "bootstrap_status": "SKIPPED"}
    if sync_gs or bootstrap:
        script_id, resolution = resolve_or_create_bound_script(token, cfg.get("script_id", ""), sheet_id)
        sync_report["script_resolution"] = resolution
        if script_id:
            sync_report.update(push_and_run_bootstrap(script_id, token, files, [sheet_id, hmac_sec, worker_url]))
    log_status, incidents = ("SKIPPED", prev_inc)
    if collect_logs:
        log_status, fetched_inc = fetch_gas_error_incidents(cfg.get("project_id", ""), token)
        incidents = fetched_inc if log_status == "OK" else prev_inc
    wrote = _persist_content_addressed_health(health_path, bundle_sha, stems, incidents)
    return {"ok": True, "code_bundle_sha256": bundle_sha, "module_stems": stems, "granted_scopes_count": len(scopes), "sync": sync_report, "logging_api_status": log_status, "open_incidents_count": len(incidents), "health_rewritten": wrote}


def main() -> int:
    ap = argparse.ArgumentParser(description="Fault-isolated 8-scope Apps Script .gs sync & GAS-ERR-* collector.")
    for flg in ("--sync-gs", "--bootstrap", "--collect-logs", "--all", "--dry-run"):
        ap.add_argument(flg, action="store_true")
    args = ap.parse_args()
    do_sync, do_boot = bool(args.all or args.sync_gs), bool(args.all or args.bootstrap)
    do_logs = bool(args.all or args.collect_logs or not (do_sync or do_boot))
    print(json.dumps(run_apps_script_ops(sync_gs=do_sync, bootstrap=do_boot, collect_logs=do_logs, dry_run=args.dry_run), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
