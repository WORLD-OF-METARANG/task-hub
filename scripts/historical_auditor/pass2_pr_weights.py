"""Companion module pass2_pr_weights for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from collections import defaultdict
from historical_auditor.slice_04 import detect_mass_format_sweep, is_ignored_path
from historical_auditor.slice_05 import classify_tier
from historical_auditor.slice_06 import allocate_proportional_shares
from historical_auditor.slice_11 import fetch_commit_files_rest
def _score_pr_contributors(distinct_humans, commit_author_candidates, commit_stats, files_by_sha, rest_commit_cache, repo_slug, eff_add, eff_del, eff_file_cnt, num, revert_pr_numbers, reverted_pr_numbers, merge_oid, reverted_commit_shas, active_commit_objs, pr_title, all_files, human_case_map, login_to_cid):
    is_multi_author = len(distinct_humans) > 1
    weights_by_low: dict[str, float] = defaultdict(float)
    commits_cnt_by_low: dict[str, int] = defaultdict(int)

    if is_multi_author and commit_author_candidates:
        for c, actors in commit_author_candidates:
            oid = c["oid"]
            st_c = commit_stats.get(oid) or {}
            c_files = files_by_sha.get(oid, [])
            c_add = int(c.get("additions") or st_c.get("additions") or 0)
            c_del = int(c.get("deletions") or st_c.get("deletions") or 0)
            c_fc = int(c.get("changedFilesIfAvailable") or st_c.get("changed_files") or len(c_files))

            has_ignored = any(is_ignored_path(f) for f in c_files)
            needs_rest_stats = (c_add == 0 and c_del == 0 and len(commit_author_candidates) <= 120) or (
                has_ignored and len(commit_author_candidates) <= 25
            )
            if needs_rest_stats:
                rest_c = fetch_commit_files_rest(repo_slug, oid, rest_commit_cache)
                if rest_c and isinstance(rest_c.get("files"), list):
                    eff_rest_files = [
                        rf for rf in rest_c["files"]
                        if isinstance(rf, dict) and rf.get("filename") and not is_ignored_path(rf["filename"])
                    ]
                    c_eff_add = sum(int(rf.get("additions") or 0) for rf in eff_rest_files)
                    c_eff_del = sum(int(rf.get("deletions") or 0) for rf in eff_rest_files)
                    c_eff_fc = len(eff_rest_files)
                    w = float(c_eff_add + c_eff_del + 10 * c_eff_fc)
                else:
                    eff_cf = [f for f in c_files if not is_ignored_path(f)]
                    ratio = (len(eff_cf) / max(len(c_files), 1)) if c_files else 1.0
                    w = float((c_add + c_del) * ratio + 10 * (len(eff_cf) if c_files else c_fc))
            else:
                eff_cf = [f for f in c_files if not is_ignored_path(f)]
                ratio = (len(eff_cf) / max(len(c_files), 1)) if c_files else 1.0
                c_eff_fc = len(eff_cf) if c_files else c_fc
                w = float((c_add + c_del) * ratio + 10 * c_eff_fc)

            share_w = w / len(actors)
            for a in actors:
                weights_by_low[a.lower()] += share_w
                commits_cnt_by_low[a.lower()] += 1
    else:
        sole_low = next(iter(distinct_humans))
        weights_by_low[sole_low] = float(max(1, eff_add + eff_del + 10 * eff_file_cnt))
        commits_cnt_by_low[sole_low] = max(1, len(commit_author_candidates))

    if any(w > 0.0 for w in weights_by_low.values()):
        weights_by_low = {low: w for low, w in weights_by_low.items() if w > 0.0}

    # Check revert & mass-format cap
    is_reverted = (num in revert_pr_numbers) or (num in reverted_pr_numbers) or (merge_oid[:7] in reverted_commit_shas)
    reverted_by = (
        "SELF_REVERT_PR" if num in revert_pr_numbers
        else reverted_pr_numbers.get(num) or reverted_commit_shas.get(merge_oid[:7])
    )
    commit_msgs = [str(c.get("messageHeadline") or "") for c in active_commit_objs]
    mass_fmt = False if is_reverted else detect_mass_format_sweep(pr_title, commit_msgs, all_files, eff_add, eff_del)
    tier, base_xp = classify_tier(eff_add + eff_del, eff_file_cnt, mass_format_capped=mass_fmt, reverted_net_zero=is_reverted)
    delivery_type = "REVERTED_NET_ZERO" if is_reverted else "MERGED_PR"
    mult = 0.0 if is_reverted else 1.0
    pool_xp = round(base_xp * mult, 1)

    # Allocate contributor shares (sum == 100.0%, sum(awarded_xp) == pool_xp)
    weights_named = {human_case_map[low]: w for low, w in weights_by_low.items()}
    allocs = allocate_proportional_shares(weights_named, pool_xp)
    contributors_list = [
        {
            "github": al["login"],
            "citizen_id": login_to_cid.get(al["login"].lower(), "PENDING_CITIZEN_ID"),
            "share_pct": al["share_pct"],
            "awarded_xp": al["awarded_xp"],
            "commits_count": commits_cnt_by_low.get(al["login"].lower(), 1),
            "effective_weight": al["effective_weight"],
        }
        for al in allocs
    ]

    return contributors_list, tier, base_xp, delivery_type, mult, pool_xp, mass_fmt, is_reverted, reverted_by
