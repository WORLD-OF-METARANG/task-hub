"""Companion module pass2_live_pr for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from historical_auditor.slice_03 import is_bot_actor
from historical_auditor.slice_05 import classify_tier
from historical_auditor.slice_07 import compute_supervisor_credits
from historical_auditor.slice_12 import resolve_commit_human_actors
def _record_live_credited_pr(num, merge_oid, pr_ref_shas, commit_objs, credited_commit_shas, credited_pr_numbers, eff_add, eff_del, eff_file_cnt, pr_author_login, unambiguous_email_map, known_logins_by_low, pr, repo_slug, merged_by_login, faulty_prs, login_to_cid, repo_code, science_branch, pr_url, pr_title, merged_at, live_pr_supervisor_reviews) -> None:
    # Already credited in verified-completions.json for authoring XP; mark all its SHAs credited
    # so Pass 3 never double-counts its commits (even after history rewrites like sso-core #56).
    if merge_oid:
        credited_commit_shas.add(merge_oid)
    for ref_sha in pr_ref_shas.get(num, []):
        credited_commit_shas.add(ref_sha)
    for c in commit_objs:
        if c.get("oid"):
            credited_commit_shas.add(c["oid"])
    credited_pr_numbers.add(num)

    _, live_base_xp = classify_tier(eff_add + eff_del, eff_file_cnt)
    live_authors_low: set[str] = set()
    if pr_author_login and not is_bot_actor(login=pr_author_login):
        live_authors_low.add(pr_author_login.lower())
    for c in commit_objs:
        ca = c.get("author") or {}
        cc = c.get("committer") or {}
        for la in resolve_commit_human_actors(
            (ca.get("user") or {}).get("login"),
            ca.get("name"),
            ca.get("email"),
            c.get("messageBody"),
            unambiguous_email_map,
            known_logins_by_low,
            committer_login=(cc.get("user") or {}).get("login"),
            committer_name=cc.get("name"),
            committer_email=cc.get("email"),
        ):
            live_authors_low.add(la.lower())
    approved_revs = [
        str(((rv or {}).get("author") or {}).get("login") or "").strip()
        for rv in ((pr.get("reviews") or {}).get("nodes") or [])
        if isinstance(rv, dict) and str(rv.get("state") or "").upper() == "APPROVED"
    ]
    live_sups = compute_supervisor_credits(
        repo_slug=repo_slug,
        pr_number=num,
        base_xp=live_base_xp,
        code_authors_lower=live_authors_low,
        approved_reviewers=approved_revs,
        merged_by=merged_by_login,
        faulty_prs=faulty_prs,
        login_to_cid=login_to_cid,
        reverted_net_zero=False,
    )
    for s_idx, sr in enumerate(live_sups, start=1):
        live_pr_supervisor_reviews.append({
            "review_uid": f"SUP-{repo_code}-LIVE-PR-{num:04d}-{s_idx}",
            "historical_task_uid": f"LIVE-PR-{repo_code}-{num:04d}",
            "target_repo": repo_slug,
            "science_branch": science_branch,
            "pr_number": num,
            "pr_url": pr_url,
            "pr_title": pr_title,
            "merged_at": merged_at,
            "pr_authors": sorted(live_authors_low) if not pr_author_login else [pr_author_login],
            "reviewer_login": sr["reviewer_login"],
            "citizen_id": sr["citizen_id"],
            "role": sr["role"],
            "pr_base_xp": live_base_xp,
            "bonus_pct": sr["bonus_pct"],
            "awarded_xp": sr["awarded_xp"],
            "status": sr["status"],
            "linked_incident_ids": sr["linked_incident_ids"],
            "reason": sr["reason"],
        })
