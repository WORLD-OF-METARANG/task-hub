"""Companion module pass4_finalize for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
from historical_auditor.pass4_dp_sup import _emit_dp_deliveries_and_sup_reviews
from historical_auditor.pass4_pr_deliv import _emit_merged_pr_deliveries
from historical_auditor.slice_15 import reconcile_repo_contributors
def _emit_tasks_and_build_repo_result(raw_work_units, repo_code, repo_slug, default_branch, science_branch, live_pr_supervisor_reviews, contributors_rest, all_commits, commit_stats, unambiguous_email_map, known_logins_by_low, live_repo_authors, cache_dir, verifier_fn, reachable_shas, first_parent, main_prs, gitflow_prs_recovered, pure_umbrella_prs_deduplicated, partial_umbrella_prs_deduplicated, non_first_parent_direct_commits_recovered, cls, live_pr_set):
    raw_work_units.sort(key=lambda u: u["sort_key"])
    tasks: list[dict[str, Any]] = []
    deliveries: list[dict[str, Any]] = []
    supervisor_reviews: list[dict[str, Any]] = []

    pr_seq = 0
    dp_seq = 0
    rev_seq = 0

    for idx, u in enumerate(raw_work_units, start=1):
        ht_uid = f"HT-{repo_code}-{idx:04d}"
        evolution_anchor = f"Evolves-From: {ht_uid}"
        src = u["source_pr_or_commits"]
        task_rec = {
            "historical_task_uid": ht_uid,
            "repo_slug": u["repo_slug"],
            "repo_code": u["repo_code"],
            "science_branch": u["science_branch"],
            "capability_domain": u["capability_domain"],
            "feature_module": u["feature_module"],
            "title_en": u["title_en"],
            "title_fa": u["title_fa"],
            "delivery_type": u["delivery_type"],
            "source_pr_or_commits": src,
            "completed_at_utc": u["completed_at_utc"],
            "key_files_touched": u["key_files_touched"],
            "loc_changed": u["loc_changed"],
            "files_changed": u["files_changed"],
            "tier": u["tier"],
            "raw_base_xp": u["raw_base_xp"],
            "delivery_multiplier": u["delivery_multiplier"],
            "effective_pool_xp": u["effective_pool_xp"],
            "mass_format_capped": u["mass_format_capped"],
            "reverted_net_zero": u["reverted_net_zero"],
            "reverted_by": u["reverted_by"],
            "is_multi_author": u["is_multi_author"],
            "contributors": u["contributors"],
            "supervisor_reviews": u["supervisor_reviews"],
            "accountability_incidents": u["accountability_incidents"],
            "evolution_ready_anchor": evolution_anchor,
        }
        tasks.append(task_rec)

        # Emit per-contributor historical-deliveries.json entries (skip REVERTED_NET_ZERO from positive deliveries)
        if not u["reverted_net_zero"]:
            if u['delivery_mode'] == 'merged_pr':
                pr_seq = _emit_merged_pr_deliveries(u, src, ht_uid, evolution_anchor, repo_code, repo_slug, science_branch, deliveries, pr_seq)
            dp_seq, rev_seq = _emit_dp_deliveries_and_sup_reviews(u, src, ht_uid, evolution_anchor, repo_code, repo_slug, science_branch, deliveries, supervisor_reviews, dp_seq, rev_seq)
    supervisor_reviews.extend(live_pr_supervisor_reviews)
    supervisor_reviews.sort(key=lambda r: (str(r.get("merged_at") or ""), int(r.get("pr_number") or 0), str(r.get("review_uid") or "")))

    reconciliation = reconcile_repo_contributors(
        repo_slug=repo_slug,
        contributors_rest=contributors_rest,
        all_commits=all_commits,
        commit_stats=commit_stats,
        unambiguous_email_map=unambiguous_email_map,
        known_logins_by_low=known_logins_by_low,
        tasks=tasks,
        supervisor_reviews=supervisor_reviews,
        live_repo_authors=live_repo_authors,
        placeholder_bot_verifier=verifier_fn,
    )

    summary = {
        "repo_slug": repo_slug,
        "repo_code": repo_code,
        "default_branch": default_branch,
        "science_branch": science_branch,
        "main_commits_total": len(reachable_shas),
        "main_first_parent_commits": len(first_parent),
        "main_non_first_parent_commits": len(reachable_shas) - len(first_parent),
        "main_merged_prs_total": len(main_prs),
        "gitflow_prs_recovered": gitflow_prs_recovered,
        "pure_umbrella_prs_deduplicated": pure_umbrella_prs_deduplicated,
        "partial_umbrella_prs_deduplicated": partial_umbrella_prs_deduplicated,
        "non_first_parent_direct_commits_recovered": non_first_parent_direct_commits_recovered,
        "unmerged_non_main_prs_excluded": cls["unmerged_non_main_excluded"],
        "reverse_sync_prs_excluded": cls["reverse_sync_excluded"],
        "live_umbrella_covered_prs_excluded": cls["live_umbrella_covered"],
        "live_credited_prs_excluded": sorted(live_pr_set),
        "historical_tasks_count": len(tasks),
        "merged_pr_tasks": sum(1 for t in tasks if t["delivery_type"] == "MERGED_PR"),
        "direct_push_tasks": sum(1 for t in tasks if t["delivery_type"] == "DIRECT_PUSH_MAIN"),
        "reverted_net_zero_tasks": sum(1 for t in tasks if t["reverted_net_zero"]),
        "mass_format_capped_tasks": sum(1 for t in tasks if t["mass_format_capped"]),
        "multi_author_pr_tasks": sum(1 for t in tasks if t["is_multi_author"]),
        "supervisor_reviews_awarded": sum(1 for r in supervisor_reviews if r["status"] == "AWARDED_DEFECT_FREE"),
        "supervisor_reviews_denied_faulty": sum(1 for r in supervisor_reviews if r["status"] == "DENIED_FAULTY_PR"),
        "total_historical_xp": round(sum(d["awarded_xp"] for d in deliveries), 1),
        "total_supervisor_xp": round(sum(r["awarded_xp"] for r in supervisor_reviews), 1),
        "contributor_reconciliation": reconciliation,
    }

    return {
        "summary": summary,
        "tasks": tasks,
        "deliveries": deliveries,
        "supervisor_reviews": supervisor_reviews,
    }
