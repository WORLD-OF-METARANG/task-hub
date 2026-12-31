#!/usr/bin/env python3
"""WORLD-OF-METARANG Declarative 17-Tab Master Sheet Manifest Compiler (<= 124 LOC, Zero Hardcoded Repo Counts)."""
from __future__ import annotations

import argparse, hashlib, json, os, sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

from sheets_compiler.auto_rca_preflight import build_auto_rca_preflight  # noqa: E402
from sheets_compiler.core_tabs import build_discussions_rows, build_issues_queue_rows, build_readmes_and_audit_rows, build_repo_registry_rows  # noqa: E402
from sheets_compiler.dao_prompt_votes_tab import build_dao_prompt_votes_rows  # noqa: E402
from sheets_compiler.dashboard_charts import build_dashboard_v3_rows  # noqa: E402
from sheets_compiler.execution_failures_tab import build_execution_failures_rows  # noqa: E402
from sheets_compiler.extended_tabs import build_contributors_rows, build_core_algorithms_rows, build_forensic_bugs_rows, build_historical_tasks_rows  # noqa: E402
from sheets_compiler.failure_harvester import harvest_execution_failures  # noqa: E402
from sheets_compiler.inquiry_prompt_tab import build_inquiry_prompt_bench_rows  # noqa: E402
from sheets_compiler.live_signals_collector import collect_live_governance_signals  # noqa: E402
from sheets_compiler.operational_tabs import build_automations_registry_rows, build_master_task_backlog_rows, build_template_schema_rows  # noqa: E402
from sheets_compiler.probabilistic_engine import run_probabilistic_telemetry  # noqa: E402
from sheets_compiler.remediation_waves_tab import build_remediation_waves_rows, load_wave_execution_state  # noqa: E402
from sheets_compiler.tab_top_monitors import prepend_all_tabular_monitors  # noqa: E402
from sheets_compiler.wave_signal_reconciler import reconcile_signals_and_waves  # noqa: E402
from sheets_compiler.workbook_tab_formulas import apply_compiled_workbook_formulas  # noqa: E402

ORG_NAME = "WORLD-OF-METARANG"
_PRETTY_TABS = ("forensic_bugs_tracker", "remediation_waves", "inquiry_prompt_bench", "dao_prompt_votes", "discussions_queue", "issues_queue", "master_task_backlog", "automations_registry", "execution_failures_ledger")

def _load_json(local_path: Path) -> dict[str, Any]:
    return json.loads(local_path.read_text(encoding="utf-8")) if local_path.is_file() else {}

def _canonical_sha256(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def compile_sheets_manifest(org_root: Path | None = None, allow_network: bool = False, check_only: bool = False) -> dict[str, Any]:
    root = org_root or HUB_ROOT.parent
    contract, reg_doc = _load_json(HUB_ROOT / "schema/master-sheet-contract.json"), _load_json(HUB_ROOT / "schema/repo-registry.json")
    hb_spec, tpl_schema_doc = _load_json(HUB_ROOT / "schema/automation-heartbeats.json"), _load_json(HUB_ROOT / "schema/template-schema.json")
    queue_doc, tasks_doc = _load_json(HUB_ROOT / "ledger/discussions-publication-queue.json"), _load_json(HUB_ROOT / "ledger/tasks-index.json")
    comp_doc, org_audit_doc = _load_json(HUB_ROOT / "ledger/verified-completions.json"), _load_json(HUB_ROOT / "ledger/org-repo-audit-report.json")
    audit_summary_doc, contrib_doc = _load_json(HUB_ROOT / "ledger/audit-summary-latest.json"), _load_json(HUB_ROOT / "ledger/contributors-master-sheet.json")
    base_f, extra_f, dispatch_doc = _load_json(HUB_ROOT / "ledger/org-forensic-issues-manifest.json"), _load_json(HUB_ROOT / "ledger/forensic-bug-manifest.json"), _load_json(HUB_ROOT / "ledger/forensic-bug-dispatch-state.json")
    f_by_id = {str(x.get("finding_id")): x for x in (base_f.get("issues") or []) if x.get("finding_id")}; f_by_id.update({str(x.get("finding_id")): x for x in (extra_f.get("issues") or []) if x.get("finding_id")})
    forensic_doc, dispatch_doc = {**base_f, "issues": list(f_by_id.values())}, {**dispatch_doc, "dispatched": {**(dispatch_doc.get("dispatched") or {}), **(dispatch_doc.get("gov_bug_intake_dispatched") or {})}}
    accountability_doc, rca_doc = _load_json(HUB_ROOT / "ledger/accountability-log.json"), _load_json(HUB_ROOT / "ledger/rca-triage-ledger.json")
    hist_doc, dao_votes_doc = _load_json(HUB_ROOT / "ledger/historical-tasks-catalog.json"), _load_json(HUB_ROOT / "ledger/dao_prompt_votes.json")
    backlog_doc, auto_reg_doc = _load_json(HUB_ROOT / "ledger/master-task-backlog.json"), _load_json(HUB_ROOT / "ledger/automations-registry.json")
    gas_health_doc, incidents_doc = _load_json(HUB_ROOT / "ledger/apps_script_health.json"), _load_json(HUB_ROOT / "ledger/forensic-incident-lessons.json")
    algo_doc, dossier_index = _load_json(root / "core-algorithms/catalog/algorithms-registry.json"), _load_json(root / "audit-engine/catalog/dossier-url-index.json")
    if not dossier_index.get("repositories"):
        prev_fbt = _load_json(HUB_ROOT / "ledger/sheets/forensic_bugs_tracker.json")
        dossier_index = {"repositories": {str(r[4]): {"dossier_url": str(r[12])} for r in (prev_fbt.get("rows") or []) if len(r) > 12 and r[4] and not str(r[0]).startswith(("INC-", "📊"))}}

    now_iso = str(audit_summary_doc.get("generated_at") or contrib_doc.get("updated_at_utc") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    allowed_domains = list(contract.get("allowed_issue_domains") or [])
    active_repos = [f"{ORG_NAME}/{r['name']}" for r in (reg_doc.get("repositories") or []) if isinstance(r, dict) and r.get("name")]
    n_repos = len(active_repos)

    readme_rows, snap_rows = build_readmes_and_audit_rows(org_audit_doc, audit_summary_doc, n_repos, now_iso, incidents_doc=incidents_doc)
    forensic_rows = build_forensic_bugs_rows(forensic_doc, dispatch_doc, accountability_doc, rca_doc, dossier_index, comp_doc=comp_doc, tasks_doc=tasks_doc, incidents_doc=incidents_doc)
    hist_rows = build_historical_tasks_rows(hist_doc)
    algo_rows = build_core_algorithms_rows(algo_doc, org_root=root) if algo_doc.get("algorithms") else [r for r in (_load_json(HUB_ROOT / "ledger/sheets/core_algorithms_registry.json").get("rows") or []) if r and not str(r[0]).startswith("📊")]
    signals = collect_live_governance_signals(HUB_ROOT, root, reg_doc, forensic_rows, tasks_doc, hb_spec, now_iso, check_only=True)
    telemetry = run_probabilistic_telemetry(signals, reg_doc, tasks_doc, comp_doc, org_audit_doc, audit_summary_doc, algo_rows, hist_rows)
    preflight = build_auto_rca_preflight(HUB_ROOT, root, reg_doc, signals, algo_rows)
    reconciled = reconcile_signals_and_waves(HUB_ROOT, root, reg_doc, signals, telemetry, tasks_doc, check_only=check_only)
    wave_rows = build_remediation_waves_rows(reconciled, load_wave_execution_state(HUB_ROOT), now_iso, preflight=preflight)
    inquiry_rows = build_inquiry_prompt_bench_rows(reconciled, wave_rows, dao_votes_doc=dao_votes_doc, hub_root=HUB_ROOT, preflight=preflight)
    dao_vote_rows = build_dao_prompt_votes_rows(dao_votes_doc, reconciled, now_iso)
    gh_tok = (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip() if (allow_network and not check_only) else ""
    live_harv = bool(allow_network and not check_only and gh_tok)

    rows_by_tab: dict[str, list[list[Any]]] = {
        "dashboard_summary": build_dashboard_v3_rows(reg_doc, comp_doc, tasks_doc, audit_summary_doc, signals, telemetry, len(forensic_rows), len(hist_rows), len(algo_rows), now_iso),
        "remediation_waves": wave_rows, "inquiry_prompt_bench": inquiry_rows, "dao_prompt_votes": dao_vote_rows,
        "discussions_queue": build_discussions_rows(queue_doc, now_iso, tasks_doc=tasks_doc, n_repos=n_repos),
        "repo_registry": build_repo_registry_rows(reg_doc), "issues_queue": build_issues_queue_rows(tasks_doc, comp_doc, rca_doc, allowed_domains, n_repos=n_repos, forensic_doc=forensic_doc, dispatch_doc=dispatch_doc),
        "repo_readmes_master": readme_rows, "org_audit_snapshots": snap_rows, "contributors_master": build_contributors_rows(contrib_doc, now_iso),
        "forensic_bugs_tracker": forensic_rows, "historical_tasks_catalog": hist_rows, "core_algorithms_registry": algo_rows,
        "template_schema": build_template_schema_rows(tpl_schema_doc, n_repos),
        "master_task_backlog": build_master_task_backlog_rows(backlog_doc, tasks_doc, comp_doc, n_repos),
        "automations_registry": build_automations_registry_rows(auto_reg_doc, hb_spec, gas_health_doc, preflight, n_repos, now_iso),
        "execution_failures_ledger": build_execution_failures_rows(harvest_execution_failures(HUB_ROOT, token=gh_tok, allow_network=live_harv, persist=not check_only)),
    }
    hdr_map = {t["tab_id"]: list(t["headers"]) for t in (contract.get("tabs") or [])}
    prepend_all_tabular_monitors(rows_by_tab, hdr_map)
    apply_compiled_workbook_formulas(rows_by_tab, hdr_map)
    if not check_only: (HUB_ROOT / "ledger/sheets").mkdir(parents=True, exist_ok=True)
    manifest_tabs: list[dict[str, Any]] = []
    for tab_spec in contract.get("tabs") or []:
        tid, headers, rows = tab_spec["tab_id"], list(tab_spec["headers"]), rows_by_tab.get(tab_spec["tab_id"], [])
        tab_payload = {"tab_id": tid, "sheet_name": tab_spec["sheet_name"], "strategy": tab_spec["strategy"], "headers": headers, "row_count": len(rows), "col_count": len(headers), "rows": rows}
        digest = _canonical_sha256(tab_payload); tab_payload["sha256"] = digest; tab_path = HUB_ROOT / tab_spec["data_path"]
        if not check_only and _load_json(tab_path).get("sha256") != digest:
            fmt = json.dumps(tab_payload, indent=2, ensure_ascii=False) if tid in _PRETTY_TABS else json.dumps(tab_payload, ensure_ascii=False, separators=(",", ":"))
            tab_path.write_text(fmt + "\n", encoding="utf-8", newline="\n")
        manifest_tabs.append({"tab_order": tab_spec["tab_order"], "tab_id": tid, "sheet_name": tab_spec["sheet_name"], "strategy": tab_spec["strategy"], "data_path": tab_spec["data_path"], "row_count": len(rows), "col_count": len(headers), "sha256": digest})
    manifest = {"schema_version": contract.get("schema_version", "1.4.0"), "contract_id": contract.get("contract_id"), "organization": ORG_NAME, "active_repositories_count": n_repos, "active_repo_full_names": active_repos, "compiled_at_utc": now_iso, "tab_count": len(manifest_tabs), "tabs": manifest_tabs, "manifest_sha256": _canonical_sha256(manifest_tabs)}
    if not check_only: (HUB_ROOT / contract["manifest_path"]).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile 17-tab Master Sheet JSON manifest and per-tab payloads.")
    parser.add_argument("--org-root", default=str(HUB_ROOT.parent)); parser.add_argument("--offline", action="store_true"); parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest = compile_sheets_manifest(Path(args.org_root), allow_network=(not args.offline and not args.check), check_only=args.check)
    if args.check:
        if _load_json(HUB_ROOT / "ledger/sheets/manifest.json").get("manifest_sha256") != manifest["manifest_sha256"]:
            print("::error::ledger/sheets/manifest.json is stale; run scripts/compile_sheets_manifest.py.", file=sys.stderr)
            return 1
        print(f"[SHEETS-MANIFEST-OK] {manifest['tab_count']} tabs verified (sha256={manifest['manifest_sha256'][:12]}).")
        return 0
    print(f"[SHEETS-MANIFEST-COMPILED] {manifest['tab_count']} tabs, {manifest['active_repositories_count']} repos, sha256={manifest['manifest_sha256'][:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
