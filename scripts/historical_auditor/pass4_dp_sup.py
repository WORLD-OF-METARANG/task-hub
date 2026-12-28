"""Companion module pass4_dp_sup for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from historical_auditor.slice_03 import to_persian_digits
def _emit_dp_deliveries_and_sup_reviews(u, src, ht_uid, evolution_anchor, repo_code, repo_slug, science_branch, deliveries, supervisor_reviews, dp_seq: int, rev_seq: int):
    if u['delivery_mode'] != 'merged_pr':
        dp_seq += 1
        pool_b = u["raw_base_xp"]
        cap_tag_en = " [Mass-Format L1 Cap]" if u["mass_format_capped"] else ""
        cap_tag_fa = " [سقف L1 فرمت انبوه]" if u["mass_format_capped"] else ""
        for c_idx, c_entry in enumerate(u["contributors"], start=1):
            suffix = f"-C{c_idx}" if len(u["contributors"]) > 1 else ""
            share = c_entry["share_pct"]
            awd = c_entry["awarded_xp"]
            if len(u["contributors"]) > 1:
                en_f = f"50% x {share:.2f}% of {pool_b:,.0f} XP → +{awd:,.1f} XP (Co-Authored Direct Push){cap_tag_en}"
                fa_f = f"۵۰٪ × {to_persian_digits(f'{share:.2f}')}٪ از {to_persian_digits(f'{pool_b:,.0f}')} امتیاز پایه ← +{to_persian_digits(f'{awd:,.1f}')} XP (پوش مستقیم مشترک){cap_tag_fa}"
            else:
                en_f = f"50% of {pool_b:,.0f} XP → +{awd:,.1f} XP (Direct Push){cap_tag_en}"
                fa_f = f"۵۰٪ از {to_persian_digits(f'{pool_b:,.0f}')} امتیاز پایه ← +{to_persian_digits(f'{awd:,.1f}')} XP (پوش مستقیم){cap_tag_fa}"
            deliveries.append({
                "delivery_uid": f"HIST-{repo_code}-DP-{dp_seq:04d}{suffix}",
                "historical_task_uid": ht_uid,
                "evolution_ready_anchor": evolution_anchor,
                "source_status": "Historical-Verified",
                "target_repo": repo_slug,
                "science_branch": science_branch,
                "capability_domain": u["capability_domain"],
                "feature_module": u["feature_module"],
                "github": c_entry["github"],
                "citizen_id": c_entry["citizen_id"],
                "delivery_mode": "direct_push",
                "pr_number": None,
                "pr_url": src["pr_url"],
                "commit_shas": src["commit_shas"],
                "commit_count": src["commit_count"],
                "merged_at": u["completed_at_utc"],
                "title": u["raw_title"],
                "tier": u["tier"],
                "loc_changed": u["loc_changed"],
                "files_changed": u["files_changed"],
                "pool_base_xp": pool_b,
                "share_pct": share,
                "is_multi_author": len(u["contributors"]) > 1,
                "mass_format_capped": u["mass_format_capped"],
                "base_xp": pool_b,
                "delivery_multiplier": 0.5,
                "awarded_xp": awd,
                "xp_formula_en": en_f,
                "xp_formula_fa": fa_f,
            })

    for s_idx, sr in enumerate(u["supervisor_reviews"], start=1):
        rev_seq += 1
        supervisor_reviews.append({
            "review_uid": f"SUP-{repo_code}-PR-{src['pr_number']:04d}-{s_idx}",
            "historical_task_uid": ht_uid,
            "target_repo": repo_slug,
            "science_branch": science_branch,
            "pr_number": src["pr_number"],
            "pr_url": src["pr_url"],
            "pr_title": u["raw_title"],
            "merged_at": u["completed_at_utc"],
            "pr_authors": [c["github"] for c in u["contributors"]],
            "reviewer_login": sr["reviewer_login"],
            "citizen_id": sr["citizen_id"],
            "role": sr["role"],
            "pr_base_xp": u["raw_base_xp"],
            "bonus_pct": sr["bonus_pct"],
            "awarded_xp": sr["awarded_xp"],
            "status": sr["status"],
            "linked_incident_ids": sr["linked_incident_ids"],
            "reason": sr["reason"],
        })

    return dp_seq, rev_seq
