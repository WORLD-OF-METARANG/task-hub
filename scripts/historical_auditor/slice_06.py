"""Companion module slice_06 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
def allocate_proportional_shares(
    weights: dict[str, float],
    pool_xp: float,
) -> list[dict[str, Any]]:
    """
    Computes exact share_pct (summing to 100.00%) and awarded_xp (summing to pool_xp)
    across contributors deterministically.
    """
    clean_items = [(k, max(0.0, float(v))) for k, v in weights.items() if k]
    if not clean_items:
        return []
    total_w = sum(v for _, v in clean_items)
    if total_w <= 0.0:
        # Equal fallback
        clean_items = [(k, 1.0) for k, _ in clean_items]
        total_w = float(len(clean_items))

    # Sort descending by weight, then alphabetically for determinism
    clean_items.sort(key=lambda kv: (-kv[1], kv[0].lower()))

    raw_shares = [(k, (v / total_w) * 100.0) for k, v in clean_items]
    rounded_shares = [round(pct, 2) for _, pct in raw_shares]
    pct_diff = round(100.0 - sum(rounded_shares), 2)
    if rounded_shares and abs(pct_diff) > 0:
        rounded_shares[0] = round(rounded_shares[0] + pct_diff, 2)

    pool_rounded = round(float(pool_xp), 1)
    if pool_rounded <= 0.0:
        awarded_list = [0.0 for _ in clean_items]
    else:
        awarded_list = [round(pool_rounded * (pct / 100.0), 1) for pct in rounded_shares]
        xp_diff = round(pool_rounded - sum(awarded_list), 1)
        if awarded_list and abs(xp_diff) > 0:
            awarded_list[0] = round(awarded_list[0] + xp_diff, 1)

    out = []
    for (k, w), pct, awd in zip(clean_items, rounded_shares, awarded_list):
        out.append({
            "login": k,
            "effective_weight": round(w, 2),
            "share_pct": pct,
            "awarded_xp": awd,
        })
    return out
