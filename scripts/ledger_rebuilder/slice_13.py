"""Companion module slice_13 for rebuild_ledgers.py."""
from __future__ import annotations

from ledger_rebuilder.slice_03 import build_profile_rel_path, resolve_tier_badge
from ledger_rebuilder.slice_04 import build_profile_url
from ledger_rebuilder.slice_06 import compute_contributor_kpi, load_citizen_roster_map, resolve_unclaimed_identity_label
from ledger_rebuilder.slice_12 import resolve_appeal_status_summary
def build_contributors_xp_doc(ranked, updated_at_iso, roster_map=None):
    if roster_map is None:
        roster_map = load_citizen_roster_map("schema/citizen-roster.json")
    contributors = []
    for idx, st in enumerate(ranked, start=1):
        gh = st["github"]
        cid = st["citizen_id"]
        is_unclaimed = bool(st["is_unclaimed"])
        profile_id = gh if is_unclaimed else cid
        tier_label, tier_slug, _ = resolve_tier_badge(st["total_xp"])
        ht_count = len(st.get("historical_task_uids") or set()) or len(st.get("historical_deliveries", []))
        sup_reviews = list(st.get("supervisor_reviews") or [])
        sup_awarded_cnt = sum(1 for r in sup_reviews if str(r.get("status") or "").upper() == "AWARDED_DEFECT_FREE")
        rel_path = build_profile_rel_path(cid, gh, is_unclaimed=is_unclaimed)
        unique_live_tasks = len(
            st.get("unique_live_task_uids")
            or {str(c.get("task_uid") or "").strip().upper() for c in st.get("completed") or [] if c.get("task_uid")}
        )
        live_prs_count = len(st.get("completed") or [])
        kpi_type, kpi_score = compute_contributor_kpi(st)
        identity_label = resolve_unclaimed_identity_label(gh, roster_map) if is_unclaimed else f"🆔 {cid}"
        contributors.append({
            "rank": idx,
            "profile_id": profile_id,
            "github_login": gh,
            "citizen_id": "PENDING_CITIZEN_ID" if is_unclaimed else cid,
            "citizen_id_status": "UNCLAIMED" if is_unclaimed else f"CLAIMED ({cid})",
            "identity_label": identity_label,
            "is_unclaimed": is_unclaimed,
            "career_tier": tier_label,
            "tier_slug": tier_slug,
            "repos_contributed_count": len(st.get("repos_touched") or set()),
            "repos_touched": sorted(st.get("repos_touched") or set()),
            "live_tasks_count": unique_live_tasks,
            "live_prs_count": live_prs_count,
            "historical_tasks_count": ht_count,
            "historical_deliveries_count": len(st.get("historical_deliveries") or []),
            "supervisor_reviews_awarded_count": sup_awarded_cnt,
            "kpi_type": kpi_type,
            "kpi_score_100": kpi_score,
            "live_xp": round(float(st.get("live_xp", 0.0)), 1),
            "historical_verified_xp": round(float(st.get("historical_xp", 0.0)), 1),
            "supervisor_arbiter_xp": round(float(st.get("supervisor_xp", 0.0)), 1),
            "active_penalties_xp": round(float(st.get("penalty_xp", 0.0)), 1),
            "author_penalty_xp": round(float(st.get("author_penalty_xp", 0.0)), 1),
            "preview_miss_xp": round(float(st.get("preview_miss_xp", 0.0)), 1),
            "appeal_status": resolve_appeal_status_summary(st),
            "net_total_xp": round(float(st.get("total_xp", 0.0)), 1),
            "profile_rel_path": rel_path,
            "profile_github_url": build_profile_url(cid, gh, is_unclaimed=is_unclaimed),
        })
    return {
        "schema_version": "2.1.0",
        "task_uid": "MR-PATH1-STEP4B-GOVERNANCE-STABILIZATION-AND-XP-RECALIBRATION",
        "updated_at": updated_at_iso,
        "formula": "Net XP = Live Task-Hub XP (Option A Multi-Repo Cap) + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties",
        "total_contributors": len(contributors),
        "claimed_count": sum(1 for c in contributors if not c["is_unclaimed"]),
        "unclaimed_count": sum(1 for c in contributors if c["is_unclaimed"]),
        "total_net_xp": round(sum(c["net_total_xp"] for c in contributors), 1),
        "contributors": contributors,
    }

CONTRIBUTORS_MASTER_SHEET_COLUMNS = [
    "rank",
    "profile_id_or_login",
    "citizen_id_status",
    "github_login",
    "career_tier",
    "repos_contributed_count",
    "live_tasks_count",
    "live_prs_count",
    "historical_tasks_count",
    "kpi_type",
    "kpi_score_100",
    "live_xp",
    "historical_verified_xp",
    "supervisor_arbiter_xp",
    "active_penalties_xp",
    "appeal_status",
    "net_total_xp",
    "profile_github_url",
    "updated_at_utc",
]
