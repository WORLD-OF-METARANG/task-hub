"""Companion module pass2_pr_unit for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from historical_auditor.slice_03 import is_bot_actor
from historical_auditor.slice_05 import infer_capability_and_titles
from historical_auditor.slice_07 import compute_supervisor_credits
from historical_auditor.slice_10 import get_merge_commit_branch_shas
def _finalize_merged_pr_unit(contributors_list, pr_author_login, pr, promoting_umbrella_mergers, num, merged_by_login, repo_slug, base_xp, faulty_prs, login_to_cid, is_reverted, merge_oid, credited_commit_shas, pr_ref_shas, l_mode, local_hist, bare_path, active_commit_objs, credited_pr_numbers, base_ref, default_branch, gitflow_prs_recovered, repo_low, pr_title, eff_files, all_files, science_branch, delivery_type, raw_work_units, merged_at, repo_code, pr_url, is_umbrella_deduped, eff_add, eff_del, eff_file_cnt, tier, mult, pool_xp, mass_fmt, reverted_by):
    # Supervisor / Human Final Code Arbiter Credit (+20%)
    # For underlying GitFlow `feature -> dev` PRs promoted by a distinct umbrella release merger,
    # include that umbrella release arbiter as a supervisor candidate (capped strictly at 20% total).
    code_authors_low = {c["github"].lower() for c in contributors_list}
    if pr_author_login and not is_bot_actor(login=pr_author_login):
        code_authors_low.add(pr_author_login.lower())
    approved_revs = [
        str(((rv or {}).get("author") or {}).get("login") or "").strip()
        for rv in ((pr.get("reviews") or {}).get("nodes") or [])
        if isinstance(rv, dict) and str(rv.get("state") or "").upper() == "APPROVED"
    ]
    for umb_m in promoting_umbrella_mergers.get(num, []):
        if umb_m.lower() not in {r.lower() for r in approved_revs} and umb_m.lower() != merged_by_login.lower():
            approved_revs.append(umb_m)
    sup_credits = compute_supervisor_credits(
        repo_slug=repo_slug,
        pr_number=num,
        base_xp=base_xp,
        code_authors_lower=code_authors_low,
        approved_reviewers=approved_revs,
        merged_by=merged_by_login,
        faulty_prs=faulty_prs,
        login_to_cid=login_to_cid,
        reverted_net_zero=is_reverted,
    )

    # Mark all commits of this credited PR so neither umbrella PRs nor Pass 3 double-count them!
    if merge_oid:
        credited_commit_shas.add(merge_oid)
    for ref_sha in pr_ref_shas.get(num, []):
        credited_commit_shas.add(ref_sha)
        if l_mode in ("REWRITTEN_SHA_REF", "GITFLOW_REWRITTEN_REF"):
            ref_meta = local_hist["meta_by_sha"].get(ref_sha) or {}
            if len(ref_meta.get("parents") or []) >= 2:
                credited_commit_shas.update(get_merge_commit_branch_shas(bare_path, ref_sha))
    for c in active_commit_objs:
        if c.get("oid"):
            credited_commit_shas.add(c["oid"])
    credited_pr_numbers.add(num)
    if base_ref != default_branch:
        gitflow_prs_recovered += 1

    linked_incs = sorted(set(faulty_prs.get((repo_low, num), [])))
    cap_dom, feat_mod, title_en, title_fa = infer_capability_and_titles(
        repo_slug, pr_title, eff_files or all_files, science_branch, delivery_type, pr_number=num
    )

    raw_work_units.append({
        "sort_ts": merged_at or "1970-01-01T00:00:00Z",
        "sort_key": (merged_at or "", 0, num),
        "repo_slug": repo_slug,
        "repo_code": repo_code,
        "science_branch": science_branch,
        "capability_domain": cap_dom,
        "feature_module": feat_mod,
        "raw_title": pr_title,
        "title_en": title_en,
        "title_fa": title_fa,
        "delivery_type": delivery_type,
        "delivery_mode": "merged_pr",
        "source_pr_or_commits": {
            "pr_number": num,
            "pr_url": pr_url,
            "base_ref": base_ref,
            "landing_mode": l_mode,
            "umbrella_deduplicated": is_umbrella_deduped,
            "merge_commit_sha": merge_oid,
            "commit_shas": [c["oid"] for c in active_commit_objs] or ([merge_oid] if merge_oid else []),
            "commit_count": max(1, len(active_commit_objs)),
        },
        "completed_at_utc": merged_at,
        "key_files_touched": (eff_files or all_files)[:15],
        "loc_changed": eff_add + eff_del,
        "files_changed": eff_file_cnt,
        "tier": tier,
        "raw_base_xp": base_xp,
        "delivery_multiplier": mult,
        "effective_pool_xp": pool_xp,
        "mass_format_capped": mass_fmt,
        "reverted_net_zero": is_reverted,
        "reverted_by": reverted_by,
        "is_multi_author": len(contributors_list) > 1,
        "contributors": contributors_list,
        "supervisor_reviews": sup_credits,
        "accountability_incidents": linked_incs,
    })

    return gitflow_prs_recovered
