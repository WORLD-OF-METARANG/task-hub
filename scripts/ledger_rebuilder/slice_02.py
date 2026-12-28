"""Companion module slice_02 for rebuild_ledgers.py."""
from __future__ import annotations

from urllib.parse import quote, urlencode
import re
from ledger_rebuilder.slice_01 import HISTORICAL_TIER_BASE_XP, SEVERITY_BASE_PENALTIES, is_valid_citizen_id, normalize_github_login
def build_claim_status_badge(citizen_id, github_login, is_unclaimed=False, roster_map=None):
    if is_unclaimed or not is_valid_citizen_id(citizen_id):
        gh_lower = normalize_github_login(github_login).lower()
        label = "Roster Verified · Pending Claim" if (roster_map and gh_lower in roster_map) else "Open-Source Contributor"
        encoded = quote(label.replace("-", "--"), safe="")
        return f"![Unclaimed Profile](https://img.shields.io/badge/Status-{encoded}-f59e0b?style=flat-square)"
    encoded = quote(f"Claimed {citizen_id}".replace("-", "--"), safe="")
    return f"![Claimed Citizen](https://img.shields.io/badge/Status-{encoded}-16a34a?style=flat-square)"

def compute_repeat_escalation_multiplier(occurrence_in_category):
    occ = int(occurrence_in_category or 1)
    if occ <= 1:
        return 1.0
    if occ == 2:
        return 1.5
    if occ == 3:
        return 2.25
    return 3.5

def compute_historical_award(tier, delivery_mode="merged_pr"):
    """Deterministic 4-tier base XP with 100% merged PR vs 50% direct-push rule."""
    base = float(HISTORICAL_TIER_BASE_XP.get(str(tier or "L1").upper(), 150.0))
    mult = 0.5 if str(delivery_mode or "").lower() == "direct_push" else 1.0
    awarded = round(base * mult, 1)
    return base, mult, awarded

FINDING_ID_FROM_UID_RE = re.compile(
    r"^MR-(?:FIX|AUDIT)-[A-Z0-9]+-((?:SEC|PERF|DEBT|ARCH|GAP)-[A-Z0-9-]+)$",
    re.IGNORECASE,
)

def extract_finding_id_from_task_uid(task_uid):
    m = FINDING_ID_FROM_UID_RE.match(str(task_uid or "").strip().upper())
    return m.group(1).upper() if m else ""

def _normalize_repo_slug_lower(repo):
    return re.sub(r"^WORLD-OF-METARANG/", "", str(repo or ""), flags=re.IGNORECASE).strip().lower()

def compute_effective_incident_penalties(record):
    """Computes active author penalty (respecting 75% Self-Remediated forgiveness) & 33% Preview Miss."""
    sev = str(record.get("severity") or "MEDIUM").upper()
    base = float(record.get("base_xp_penalty", SEVERITY_BASE_PENALTIES.get(sev, -150.0)))
    if base > 0:
        base = -base
    occ = int(record.get("occurrence_in_category", 1) or 1)
    mult = float(record.get("repeat_escalation_multiplier") or compute_repeat_escalation_multiplier(occ))

    raw_base_escalated = record.get("base_escalated_penalty_xp")
    if raw_base_escalated is None:
        raw_base_escalated = record.get("effective_xp_penalty", round(base * mult, 1))
    base_escalated = float(raw_base_escalated)
    if base_escalated > 0:
        base_escalated = -base_escalated
    base_escalated = round(base_escalated, 1)

    forgiveness_pct = float(record.get("self_remediation_forgiveness_pct", 75) or 75)
    remed_status = str(record.get("remediation_status") or "").strip().upper()
    calibration_reason = str(record.get("calibration_reason") or "").strip().upper()
    is_calibrated_excluded = calibration_reason == "EXCLUDED_MIGRATION_BOOTSTRAP_OR_MERGE_COMMIT"
    is_self_remediated = remed_status == "SELF_REMEDIATED" or bool(record.get("self_remediated"))
    if is_calibrated_excluded:
        active_author_xp = 0.0
        forgiven_xp = 0.0
    elif is_self_remediated:
        active_author_xp = round(base_escalated * (1.0 - forgiveness_pct / 100.0), 1)
        forgiven_xp = round(abs(base_escalated - active_author_xp), 1)
    else:
        active_author_xp = round(base_escalated, 1)
        forgiven_xp = 0.0

    pm = record.get("preview_miss_reviewer") or {}
    pm_applicable = bool(pm.get("applicable")) and bool(normalize_github_login(pm.get("github_login")))
    if pm_applicable:
        pm_raw = pm.get("xp_penalty")
        if pm_raw is not None:
            pm_xp = round(float(pm_raw), 1)
        else:
            pct = float(pm.get("shared_liability_pct", 33) or 33) / 100.0
            pm_xp = round(base * pct, 1)
        if pm_xp > 0:
            pm_xp = -pm_xp
    else:
        pm_xp = 0.0

    return {
        "base_xp_penalty": round(base, 1),
        "repeat_escalation_multiplier": mult,
        "base_escalated_penalty_xp": base_escalated,
        "effective_xp_penalty": 0.0 if is_calibrated_excluded else base_escalated,
        "effective_penalty_xp": active_author_xp,
        "forgiven_xp": forgiven_xp,
        "active_author_xp": active_author_xp,
        "calibrated_excluded": is_calibrated_excluded,
        "preview_miss_applicable": pm_applicable,
        "preview_miss_xp": pm_xp,
    }
