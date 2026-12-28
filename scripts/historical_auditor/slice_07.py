"""Companion module slice_07 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
from historical_auditor.slice_01 import SUPERVISOR_BONUS_RATE
from historical_auditor.slice_03 import is_bot_actor
def compute_supervisor_credits(
    repo_slug: str,
    pr_number: int,
    base_xp: float,
    code_authors_lower: set[str],
    approved_reviewers: list[str],
    merged_by: str | None,
    faulty_prs: dict[tuple[str, int], list[str]],
    login_to_cid: dict[str, str],
    reverted_net_zero: bool = False,
) -> list[dict[str, Any]]:
    """
    Awards +20% Supervisor & Final Human Code Arbiter Credit for defect-free merged PRs
    approved or reviewed-and-merged by human supervisor(s) distinct from the PR's code authors.
    Strictly 0 XP if the PR introduced an attributed engineering fault in accountability-log.json.
    """
    if reverted_net_zero or base_xp <= 0.0:
        return []

    supervisors: dict[str, set[str]] = {}
    canonical_case: dict[str, str] = {}

    for rev in approved_reviewers or []:
        clean = str(rev or "").strip().lstrip("@")
        if not clean or is_bot_actor(login=clean):
            continue
        low = clean.lower()
        if low in code_authors_lower:
            continue
        canonical_case.setdefault(low, clean)
        supervisors.setdefault(low, set()).add("APPROVED_REVIEWER")

    if merged_by:
        clean_m = str(merged_by).strip().lstrip("@")
        if clean_m and not is_bot_actor(login=clean_m):
            low_m = clean_m.lower()
            if low_m not in code_authors_lower:
                canonical_case.setdefault(low_m, clean_m)
                supervisors.setdefault(low_m, set()).add("FINAL_MERGER_ARBITER")

    if not supervisors:
        return []

    linked_incidents = faulty_prs.get((repo_slug.lower(), int(pr_number)), [])
    sorted_lows = sorted(supervisors.keys())
    n_sup = len(sorted_lows)

    results = []
    if linked_incidents:
        for low in sorted_lows:
            login = canonical_case[low]
            roles = supervisors[low]
            role_lbl = "APPROVED_AND_MERGED" if len(roles) >= 2 else next(iter(roles))
            results.append({
                "reviewer_login": login,
                "citizen_id": login_to_cid.get(low, "PENDING_CITIZEN_ID"),
                "role": role_lbl,
                "bonus_pct": 0.0,
                "awarded_xp": 0.0,
                "status": "DENIED_FAULTY_PR",
                "linked_incident_ids": sorted(set(linked_incidents)),
                "reason": "PR introduced attributed engineering fault(s) in accountability-log.json; 0 XP supervisor bonus (-33% Preview Miss applies).",
            })
        return results

    total_bonus_xp = round(float(base_xp) * SUPERVISOR_BONUS_RATE, 1)
    per_pct = round(20.0 / n_sup, 2)
    pct_list = [per_pct for _ in sorted_lows]
    pct_diff = round(20.0 - sum(pct_list), 2)
    if pct_list and abs(pct_diff) > 0:
        pct_list[0] = round(pct_list[0] + pct_diff, 2)

    xp_list = [round(total_bonus_xp / n_sup, 1) for _ in sorted_lows]
    xp_diff = round(total_bonus_xp - sum(xp_list), 1)
    if xp_list and abs(xp_diff) > 0:
        xp_list[0] = round(xp_list[0] + xp_diff, 1)

    for low, bpct, axp in zip(sorted_lows, pct_list, xp_list):
        login = canonical_case[low]
        roles = supervisors[low]
        role_lbl = "APPROVED_AND_MERGED" if len(roles) >= 2 else next(iter(roles))
        results.append({
            "reviewer_login": login,
            "citizen_id": login_to_cid.get(low, "PENDING_CITIZEN_ID"),
            "role": role_lbl,
            "bonus_pct": bpct,
            "awarded_xp": axp,
            "status": "AWARDED_DEFECT_FREE",
            "linked_incident_ids": [],
            "reason": "Defect-free merged PR formally approved/arbitrated by human supervisor distinct from code author(s).",
        })
    return results
