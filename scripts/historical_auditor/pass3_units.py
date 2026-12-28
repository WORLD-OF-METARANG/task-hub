"""Companion module pass3_units for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from historical_auditor.slice_01 import ORG
from historical_auditor.slice_04 import detect_mass_format_sweep
from historical_auditor.slice_05 import classify_tier, infer_capability_and_titles
from historical_auditor.slice_06 import allocate_proportional_shares
def _append_direct_push_work_units(dp_groups, raw_work_units, repo_slug, repo_code, repo_low, science_branch, login_to_cid, faulty_shas) -> None:
    for grp in dp_groups:
        actors_canonical = grp[0]["actors"]
        is_reverted = grp[0]["is_reverted"]
        reverted_by = grp[0]["reverted_by"]
        all_files = list(dict.fromkeys(f for x in grp for f in x["files"]))
        eff_files = list(dict.fromkeys(f for x in grp for f in x["eff_files"]))
        eff_add = sum(x["eff_add"] for x in grp)
        eff_del = sum(x["eff_del"] for x in grp)
        eff_file_cnt = len(eff_files)
        shas = [x["sha"] for x in grp]
        subjects = [x["subject"] for x in grp]
        lead_title = subjects[-1] if subjects else f"Direct push ({len(shas)} commits)"
        last_iso = grp[-1]["committed_at"]
        head_sha = shas[-1]
        commit_url = f"https://github.com/{ORG}/{repo_slug}/commit/{head_sha}"

        mass_fmt = False if is_reverted else detect_mass_format_sweep(lead_title, subjects, all_files, eff_add, eff_del)
        tier, base_xp = classify_tier(eff_add + eff_del, eff_file_cnt, mass_format_capped=mass_fmt, reverted_net_zero=is_reverted)
        delivery_type = "REVERTED_NET_ZERO" if is_reverted else "DIRECT_PUSH_MAIN"
        mult = 0.0 if is_reverted else 0.5
        pool_xp = round(base_xp * mult, 1)

        total_w = float(max(1, eff_add + eff_del + 10 * eff_file_cnt))
        dp_weights = {a: total_w / len(actors_canonical) for a in actors_canonical}
        dp_allocs = allocate_proportional_shares(dp_weights, pool_xp)
        dp_contribs = [
            {
                "github": al["login"],
                "citizen_id": login_to_cid.get(al["login"].lower(), "PENDING_CITIZEN_ID"),
                "share_pct": al["share_pct"],
                "awarded_xp": al["awarded_xp"],
                "commits_count": len(shas),
                "effective_weight": al["effective_weight"],
            }
            for al in dp_allocs
        ]

        linked_incs: list[str] = []
        for s in shas:
            linked_incs.extend(faulty_shas.get((repo_low, s.lower()), []))
        linked_incs = sorted(set(linked_incs))

        cap_dom, feat_mod, title_en, title_fa = infer_capability_and_titles(
            repo_slug, lead_title, eff_files or all_files, science_branch, delivery_type, pr_number=None
        )
        raw_work_units.append({
            "sort_ts": last_iso or "1970-01-01T00:00:00Z",
            "sort_key": (last_iso or "", 1, head_sha),
            "repo_slug": repo_slug,
            "repo_code": repo_code,
            "science_branch": science_branch,
            "capability_domain": cap_dom,
            "feature_module": feat_mod,
            "raw_title": lead_title,
            "title_en": title_en,
            "title_fa": title_fa,
            "delivery_type": delivery_type,
            "delivery_mode": "direct_push",
            "source_pr_or_commits": {
                "pr_number": None,
                "pr_url": commit_url,
                "merge_commit_sha": head_sha,
                "commit_shas": shas,
                "commit_count": len(shas),
            },
            "completed_at_utc": last_iso,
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
            "is_multi_author": len(dp_contribs) > 1,
            "contributors": dp_contribs,
            "supervisor_reviews": [],
            "accountability_incidents": linked_incs,
        })
