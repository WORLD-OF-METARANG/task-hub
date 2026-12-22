"""CLI entrypoint for WORLD-OF-METARANG Autonomous RCA Comment-to-Milestone Engine (GOV-RCA-12)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import MAX_ESCALATIONS_PER_RUN
from .cross_repo_correlator import correlate_rca_blueprint, inspect_code_scanning_alerts
from .milestone_scheduler import (
    LEDGER_PATH,
    load_triage_ledger,
    save_triage_ledger,
    schedule_rca_escalation,
)
from .recurrence_detector import evaluate_escalation_candidates
from .signal_collector import CURSOR_PATH, collect_org_issue_signals, save_cursor


def run_rca_cycle(
    *,
    dry_run: bool = True,
    max_escalations: int = MAX_ESCALATIONS_PER_RUN,
    target_issue: str | None = None,
    token: str | None = None,
    ledger_path: Path = LEDGER_PATH,
    cursor_path: Path = CURSOR_PATH,
) -> dict[str, Any]:
    """Execute one full Zero-KV RCA triage cycle and persist Git ledger/cursor state."""
    capped = min(max(1, int(max_escalations)), MAX_ESCALATIONS_PER_RUN)
    ledger = load_triage_ledger(ledger_path)
    existing_ids = set((ledger.get("records") or {}).keys())

    collected = collect_org_issue_signals(
        token=token,
        cursor_path=cursor_path,
        target_issue=target_issue or None,
    )
    candidates = evaluate_escalation_candidates(
        collected["open_issues"],
        collected["closed_issues"],
        existing_ledger_ids=existing_ids,
        max_escalations=capped,
    )

    results: list[dict[str, Any]] = []
    for cand in candidates:
        blueprint = correlate_rca_blueprint(cand, token=token, allow_network=True)
        outcome = schedule_rca_escalation(cand, blueprint, ledger, token=token, dry_run=dry_run)
        results.append({"candidate_ref": f"{cand['issue']['repo']}#{cand['issue']['number']}", "blueprint": blueprint, "outcome": outcome})

    core_cs = inspect_code_scanning_alerts("core-microservices", token=token, allow_network=True)

    if not dry_run:
        save_triage_ledger(ledger, ledger_path)
        save_cursor(collected["cursor"], cursor_path)

    return {
        "dry_run": dry_run,
        "active_repos_count": collected["active_repos_count"],
        "open_issues_scanned": len(collected["open_issues"]),
        "closed_issues_scanned": len(collected["closed_issues"]),
        "escalations_selected": len(candidates),
        "kv_writes_count": 0,
        "core_microservices_code_scanning": core_cs,
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WORLD-OF-METARANG GOV-RCA-12 Comment-to-Milestone Engine")
    parser.add_argument("--dry-run", action="store_true", help="Plan escalations without creating GitHub issues/milestones/comments.")
    parser.add_argument("--max-escalations", type=int, default=MAX_ESCALATIONS_PER_RUN, help="Max escalations per run (capped at 3).")
    parser.add_argument("--target-issue", default="", help="Optional single issue filter (e.g. web-nextjs#224).")
    parser.add_argument("--output-json", default="", help="Optional path to write full JSON summary.")
    args = parser.parse_args(argv)

    summary = run_rca_cycle(
        dry_run=args.dry_run,
        max_escalations=args.max_escalations,
        target_issue=args.target_issue.strip() or None,
    )
    rendered = json.dumps(summary, indent=2, ensure_ascii=False)
    if args.output_json:
        Path(args.output_json).write_text(rendered + "\n", encoding="utf-8", newline="\n")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
