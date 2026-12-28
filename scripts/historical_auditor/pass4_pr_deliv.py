"""Companion module pass4_pr_deliv for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from historical_auditor.slice_03 import to_persian_digits
def _emit_merged_pr_deliveries(u, src, ht_uid, evolution_anchor, repo_code, repo_slug, science_branch, deliveries, pr_seq: int) -> int:
    pr_seq += 1
    pr_num = src["pr_number"]
    for c_idx, c_entry in enumerate(u["contributors"], start=1):
        suffix = f"-C{c_idx}" if len(u["contributors"]) > 1 else ""
        share = c_entry["share_pct"]
        pool_b = u["raw_base_xp"]
        awd = c_entry["awarded_xp"]
        if len(u["contributors"]) > 1:
            en_f = f"{share:.2f}% share of {pool_b:,.0f} XP → +{awd:,.1f} XP (Multi-Author Merged PR)"
            fa_f = f"سهم {to_persian_digits(f'{share:.2f}')}٪ از {to_persian_digits(f'{pool_b:,.0f}')} امتیاز پایه ← +{to_persian_digits(f'{awd:,.1f}')} XP (PR چندنفره)"
        else:
            cap_tag_en = " [Mass-Format L1 Cap]" if u["mass_format_capped"] else ""
            cap_tag_fa = " [سقف L1 فرمت انبوه]" if u["mass_format_capped"] else ""
            en_f = f"100% of {pool_b:,.0f} XP → +{awd:,.1f} XP (Merged PR){cap_tag_en}"
            fa_f = f"۱۰۰٪ از {to_persian_digits(f'{pool_b:,.0f}')} امتیاز پایه ← +{to_persian_digits(f'{awd:,.1f}')} XP (PR مرج‌شده){cap_tag_fa}"
        deliveries.append({
            "delivery_uid": f"HIST-{repo_code}-PR-{pr_num:04d}{suffix}",
            "historical_task_uid": ht_uid,
            "evolution_ready_anchor": evolution_anchor,
            "source_status": "Historical-Verified",
            "target_repo": repo_slug,
            "science_branch": science_branch,
            "capability_domain": u["capability_domain"],
            "feature_module": u["feature_module"],
            "github": c_entry["github"],
            "citizen_id": c_entry["citizen_id"],
            "delivery_mode": "merged_pr",
            "pr_number": pr_num,
            "pr_url": src["pr_url"],
            "commit_shas": src["commit_shas"],
            "commit_count": c_entry["commits_count"],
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
            "delivery_multiplier": 1.0,
            "awarded_xp": awd,
            "xp_formula_en": en_f,
            "xp_formula_fa": fa_f,
        })
    return pr_seq
