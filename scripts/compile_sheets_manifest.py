#!/usr/bin/env python3
"""
WORLD-OF-METARANG Declarative 10-Tab Master Sheet Manifest Compiler.
Reads schema/master-sheet-contract.json and live Git ledgers (zero hardcoded repo counts)
to emit ledger/sheets/manifest.json + ledger/sheets/<tab_id>.json with SHA-256 digests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.core_tabs import (  # noqa: E402
    build_discussions_rows,
    build_issues_queue_rows,
    build_readmes_and_audit_rows,
    build_repo_registry_rows,
)
from sheets_compiler.dashboard_charts import build_dashboard_v3_rows  # noqa: E402
from sheets_compiler.extended_tabs import (  # noqa: E402
    build_contributors_rows,
    build_core_algorithms_rows,
    build_forensic_bugs_rows,
    build_historical_tasks_rows,
)
from sheets_compiler.live_signals_collector import collect_live_governance_signals  # noqa: E402
from sheets_compiler.probabilistic_engine import run_probabilistic_telemetry  # noqa: E402

ORG_NAME = "WORLD-OF-METARANG"


def _load_json(local_path: Path, raw_fallback_url: str = "", allow_network: bool = True) -> dict[str, Any]:
    if local_path.is_file():
        return json.loads(local_path.read_text(encoding="utf-8"))
    if allow_network and raw_fallback_url:
        try:
            req = urllib.request.Request(raw_fallback_url, headers={"User-Agent": "MetaRang-Sheets-Compiler/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            return {}
    return {}


def _canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def compile_sheets_manifest(org_root: Path | None = None, allow_network: bool = True, check_only: bool = False) -> dict[str, Any]:
    root = org_root or HUB_ROOT.parent
    contract = _load_json(HUB_ROOT / "schema" / "master-sheet-contract.json")
    reg_doc = _load_json(HUB_ROOT / "schema" / "repo-registry.json")
    hb_spec = _load_json(HUB_ROOT / "schema" / "automation-heartbeats.json", allow_network=False)
    queue_doc = _load_json(HUB_ROOT / "ledger" / "discussions-publication-queue.json")
    tasks_doc = _load_json(HUB_ROOT / "ledger" / "tasks-index.json")
    comp_doc = _load_json(HUB_ROOT / "ledger" / "verified-completions.json")
    org_audit_doc = _load_json(HUB_ROOT / "ledger" / "org-repo-audit-report.json")
    audit_summary_doc = _load_json(HUB_ROOT / "ledger" / "audit-summary-latest.json")
    contrib_doc = _load_json(HUB_ROOT / "ledger" / "contributors-master-sheet.json")
    forensic_doc = _load_json(HUB_ROOT / "ledger" / "org-forensic-issues-manifest.json")
    dispatch_doc = _load_json(HUB_ROOT / "ledger" / "forensic-bug-dispatch-state.json")
    accountability_doc = _load_json(HUB_ROOT / "ledger" / "accountability-log.json")
    rca_doc = _load_json(HUB_ROOT / "ledger" / "rca-triage-ledger.json")
    hist_doc = _load_json(HUB_ROOT / "ledger" / "historical-tasks-catalog.json")
    algo_doc = _load_json(
        root / "core-algorithms" / "catalog" / "algorithms-registry.json",
        f"https://raw.githubusercontent.com/{ORG_NAME}/core-algorithms/main/catalog/algorithms-registry.json",
        allow_network=allow_network,
    )
    dossier_index = _load_json(
        root / "audit-engine" / "catalog" / "dossier-url-index.json",
        f"https://raw.githubusercontent.com/{ORG_NAME}/audit-engine/main/catalog/dossier-url-index.json",
        allow_network=allow_network,
    )
    if not dossier_index.get("repositories"):
        prev_fbt = _load_json(HUB_ROOT / "ledger" / "sheets" / "forensic_bugs_tracker.json", allow_network=False)
        dossier_index = {"repositories": {str(r[4]): {"dossier_url": str(r[12])} for r in (prev_fbt.get("rows") or []) if len(r) > 12 and r[4]}}

    now_iso = str(
        audit_summary_doc.get("generated_at")
        or contrib_doc.get("updated_at_utc")
        or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    allowed_domains = list(contract.get("allowed_issue_domains") or [])
    active_repos = [
        f"{ORG_NAME}/{r['name']}" for r in (reg_doc.get("repositories") or []) if isinstance(r, dict) and r.get("name")
    ]
    n_repos = len(active_repos)

    readme_rows, snap_rows = build_readmes_and_audit_rows(org_audit_doc, audit_summary_doc, n_repos, now_iso)
    forensic_rows = build_forensic_bugs_rows(
        forensic_doc, dispatch_doc, accountability_doc, rca_doc, dossier_index, comp_doc=comp_doc, tasks_doc=tasks_doc
    )
    hist_rows = build_historical_tasks_rows(hist_doc)
    algo_rows = build_core_algorithms_rows(algo_doc) if algo_doc.get("algorithms") else list(
        _load_json(HUB_ROOT / "ledger" / "sheets" / "core_algorithms_registry.json", allow_network=False).get("rows") or []
    )
    signals = collect_live_governance_signals(
        HUB_ROOT, root, reg_doc, forensic_rows, tasks_doc, hb_spec, now_iso, check_only=check_only
    )
    telemetry = run_probabilistic_telemetry(
        signals, reg_doc, tasks_doc, comp_doc, org_audit_doc, audit_summary_doc, algo_rows, hist_rows
    )

    rows_by_tab: dict[str, list[list[Any]]] = {
        "discussions_queue": build_discussions_rows(queue_doc, now_iso),
        "repo_registry": build_repo_registry_rows(reg_doc),
        "issues_queue": build_issues_queue_rows(tasks_doc, comp_doc, rca_doc, allowed_domains),
        "dashboard_summary": build_dashboard_v3_rows(
            reg_doc, comp_doc, tasks_doc, audit_summary_doc, signals, telemetry,
            len(forensic_rows), len(hist_rows), len(algo_rows), now_iso,
        ),
        "repo_readmes_master": readme_rows,
        "org_audit_snapshots": snap_rows,
        "contributors_master": build_contributors_rows(contrib_doc, now_iso),
        "forensic_bugs_tracker": forensic_rows,
        "historical_tasks_catalog": hist_rows,
        "core_algorithms_registry": algo_rows,
    }

    out_dir = HUB_ROOT / "ledger" / "sheets"
    if not check_only:
        out_dir.mkdir(parents=True, exist_ok=True)

    manifest_tabs: list[dict[str, Any]] = []
    for tab_spec in contract.get("tabs") or []:
        tid = tab_spec["tab_id"]
        headers = list(tab_spec["headers"])
        rows = rows_by_tab.get(tid, [])
        tab_payload = {
            "tab_id": tid,
            "sheet_name": tab_spec["sheet_name"],
            "strategy": tab_spec["strategy"],
            "headers": headers,
            "row_count": len(rows),
            "col_count": len(headers),
            "rows": rows,
        }
        digest = _canonical_sha256(tab_payload)
        tab_payload["sha256"] = digest
        tab_path = HUB_ROOT / tab_spec["data_path"]
        prev_sha = _load_json(tab_path, allow_network=False).get("sha256") if tab_path.is_file() else ""
        if not check_only and prev_sha == digest:
            manifest_tabs.append({
                "tab_order": tab_spec["tab_order"],
                "tab_id": tid,
                "sheet_name": tab_spec["sheet_name"],
                "strategy": tab_spec["strategy"],
                "data_path": tab_spec["data_path"],
                "row_count": len(rows),
                "col_count": len(headers),
                "sha256": digest,
            })
            continue
        serialized = (
            json.dumps(tab_payload, indent=2, ensure_ascii=False) + "\n"
            if tid == "forensic_bugs_tracker"
            else json.dumps(tab_payload, ensure_ascii=False, separators=(",", ":")) + "\n"
        )
        if not check_only:
            tab_path.write_text(serialized, encoding="utf-8", newline="\n")
        manifest_tabs.append({
            "tab_order": tab_spec["tab_order"],
            "tab_id": tid,
            "sheet_name": tab_spec["sheet_name"],
            "strategy": tab_spec["strategy"],
            "data_path": tab_spec["data_path"],
            "row_count": len(rows),
            "col_count": len(headers),
            "sha256": digest,
        })

    manifest = {
        "schema_version": contract.get("schema_version", "1.0.0"),
        "contract_id": contract.get("contract_id"),
        "organization": ORG_NAME,
        "active_repositories_count": n_repos,
        "active_repo_full_names": active_repos,
        "compiled_at_utc": now_iso,
        "tab_count": len(manifest_tabs),
        "tabs": manifest_tabs,
    }
    manifest["manifest_sha256"] = _canonical_sha256(manifest_tabs)

    if not check_only:
        manifest_path = HUB_ROOT / contract["manifest_path"]
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile 10-tab Master Sheet JSON manifest and per-tab payloads.")
    parser.add_argument("--org-root", default=str(HUB_ROOT.parent), help="Parent directory containing sibling repos")
    parser.add_argument("--offline", action="store_true", help="Disable raw GitHub fallback fetches")
    parser.add_argument("--check", action="store_true", help="Verify compiled manifest matches committed files")
    args = parser.parse_args()

    manifest = compile_sheets_manifest(Path(args.org_root), allow_network=not args.offline, check_only=args.check)
    if args.check:
        committed = _load_json(HUB_ROOT / "ledger" / "sheets" / "manifest.json")
        if committed.get("manifest_sha256") != manifest["manifest_sha256"]:
            print("::error::ledger/sheets/manifest.json is stale; run scripts/compile_sheets_manifest.py.", file=sys.stderr)
            return 1
        print(f"[SHEETS-MANIFEST-OK] {manifest['tab_count']} tabs verified (sha256={manifest['manifest_sha256'][:12]}).")
        return 0

    print(f"[SHEETS-MANIFEST-COMPILED] {manifest['tab_count']} tabs, {manifest['active_repositories_count']} repos, sha256={manifest['manifest_sha256'][:12]}")
    for t in manifest["tabs"]:
        print(f"  {t['tab_order']:02d}. {t['sheet_name']:26s} | rows={t['row_count']:5d} | cols={t['col_count']:2d} | {t['strategy']:22s} | {t['sha256'][:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
