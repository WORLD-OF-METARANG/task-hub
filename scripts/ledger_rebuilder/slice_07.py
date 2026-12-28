"""Companion module slice_07 for rebuild_ledgers.py."""
from __future__ import annotations

from collections import defaultdict
from ledger_rebuilder.slice_01 import is_valid_citizen_id, normalize_github_login
def recalibrate_multi_repo_completions(completions_doc, tasks_doc=None):
    """
    Option A (`MR-PATH1-STEP4B`) — Retroactive & Deterministic Multi-Repo XP Cap:
    Groups live verified completions by (contributor, Task-UID). For a Task-UID delivered
    across N repos, caps cumulative XP strictly to:
        TotalTaskXP = BaseScore * avg(Q_exec) * gamma_SLA * min(2.0, 1.0 + 0.05 * (N - 1))
    and distributes TotalTaskXP cleanly across the N records so sum(final_score) == TotalTaskXP.
    """
    completions = (completions_doc or {}).get("completions") or []
    if not completions:
        return {"changed": False, "groups_recalibrated": 0, "total_old_xp": 0.0, "total_new_xp": 0.0}

    tasks_by_uid = {}
    for t in (tasks_doc or {}).get("tasks") or []:
        uid = str(t.get("task_uid") or "").strip().upper()
        if uid:
            tasks_by_uid[uid] = t

    groups = defaultdict(list)
    for c in completions:
        if not isinstance(c, dict):
            continue
        gh = normalize_github_login(c.get("github")).lower()
        cid = str(c.get("citizen_id") or "").strip().upper()
        uid = str(c.get("task_uid") or "").strip().upper()
        owner_key = cid if is_valid_citizen_id(cid) else gh
        groups[(owner_key, uid)].append(c)

    changed = False
    groups_recalibrated = 0
    total_old_xp = 0.0
    total_new_xp = 0.0

    for (_owner_key, uid), items in groups.items():
        n = len(items)
        old_sum = round(sum(float(i.get("final_score", 0.0)) for i in items), 1)
        total_old_xp = round(total_old_xp + old_sum, 1)

        task_meta = tasks_by_uid.get(uid) or {}
        raw_bases = [
            float(i.get("raw_base_score") or i.get("base_score") or 0.0)
            for i in items
            if float(i.get("raw_base_score") or i.get("base_score") or 0.0) > 0
        ]
        canonical_base = float(task_meta.get("base_score") or (max(raw_bases) if raw_bases else 250.0))
        if n == 1:
            # Preserve single-repo verified records verbatim while stamping Option A metadata
            item = items[0]
            single_xp = round(float(item.get("final_score", 0.0)), 1)
            total_new_xp = round(total_new_xp + single_xp, 1)
            if (
                item.get("multi_repo_count") != 1
                or item.get("multi_repo_multiplier") != 1.0
                or item.get("task_total_xp") != single_xp
            ):
                item["raw_base_score"] = round(float(item.get("raw_base_score") or item.get("base_score") or canonical_base), 1)
                item["multi_repo_count"] = 1
                item["multi_repo_multiplier"] = 1.0
                item["task_total_xp"] = single_xp
                changed = True
            continue

        avg_q = sum(float(i.get("q_exec", 1.0)) for i in items) / n
        gamma_sla_vals = [float(i.get("gamma_sla", 1.0)) for i in items if float(i.get("gamma_sla", 1.0)) > 0]
        gamma_sla = (sum(gamma_sla_vals) / len(gamma_sla_vals)) if gamma_sla_vals else 1.0
        mult = round(min(2.0, 1.0 + 0.05 * (n - 1)), 4)
        total_task_xp = round(canonical_base * avg_q * gamma_sla * mult, 1)
        total_new_xp = round(total_new_xp + total_task_xp, 1)

        per_entry = round(total_task_xp / n, 1)
        group_changed = False
        computed_shares = []
        for idx, item in enumerate(items):
            share_xp = round(total_task_xp - per_entry * (n - 1), 1) if idx == n - 1 else per_entry
            computed_shares.append(share_xp)
            if (
                round(float(item.get("final_score", 0.0)), 1) != share_xp
                or int(item.get("multi_repo_count") or 0) != n
                or round(float(item.get("multi_repo_multiplier", 0.0)), 4) != mult
                or round(float(item.get("task_total_xp", 0.0)), 1) != total_task_xp
                or round(float(item.get("raw_base_score") or 0.0), 1) != round(canonical_base, 1)
            ):
                group_changed = True
        if group_changed:
            norm_base = int(canonical_base) if float(canonical_base).is_integer() else round(canonical_base, 1)
            for idx, item in enumerate(items):
                item["raw_base_score"] = norm_base
                item["base_score"] = norm_base
                item["gamma_multiplier"] = mult
                item["multi_repo_count"] = n
                item["multi_repo_multiplier"] = mult
                item["task_total_xp"] = total_task_xp
                item["final_score"] = computed_shares[idx]
            changed = True
            groups_recalibrated += 1

    return {
        "changed": changed,
        "groups_recalibrated": groups_recalibrated,
        "total_old_xp": total_old_xp,
        "total_new_xp": total_new_xp,
    }
