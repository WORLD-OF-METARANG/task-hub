#!/usr/bin/env python3
"""
Rebuilds all Markdown views (sciences/*.md, contributors/LEADERBOARD.md,
contributors/ACTIVE_ROSTER.md, contributors/profiles/<HM-ID>.md, and
contributors/profiles/unclaimed/<github_login>.md) AND injects the live
Bilingual Developer Hall-of-Fame & XP Ranking Showcase directly into
README.md for WORLD-OF-METARANG/task-hub.

Dual-Ledger Formula (`MR-RESUME-PILOT-01` / `GOV-PROTO-2026-001`):
    Net XP = Live Task-Hub XP + Historical-Verified XP - Active Accountability Penalties
    (strictly NO zero floor: negative net balances are preserved and sorted verbatim).
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import time
import urllib.error
import urllib.request
from collections import defaultdict
from urllib.parse import quote, urlencode

README_START_MARKER = "<!-- METARANG-DEVELOPER-RANKING:START -->"
README_END_MARKER = "<!-- METARANG-DEVELOPER-RANKING:END -->"
GITHUB_ORG = "WORLD-OF-METARANG"
HUB_REPO = "task-hub"
APPEAL_PENDING_STATUS_FA = "⚖️ اعتراض مستند ثبت‌شده — در صف رسیدگی داوران هوشمند حاکمیتی"

VALID_CITIZEN_ID_RE = re.compile(r"^HM-\d{4,10}$")
SEVERITY_BASE_PENALTIES = {"CRITICAL": -800.0, "HIGH": -400.0, "MEDIUM": -150.0}
HISTORICAL_TIER_BASE_XP = {"L1": 150.0, "L2": 350.0, "L3": 700.0, "L4": 1200.0}


def build_appeal_defense_url(github_login, citizen_id, incident_ids, is_unclaimed=False):
    clean_login = normalize_github_login(github_login)
    clean_cid = (
        "PENDING_CITIZEN_BINDING"
        if is_unclaimed or not is_valid_citizen_id(citizen_id)
        else str(citizen_id).strip().upper()
    )
    unique_ids = []
    seen = set()
    for raw_id in incident_ids or []:
        inc = str(raw_id or "").strip().upper()
        if inc and inc not in seen:
            seen.add(inc)
            unique_ids.append(inc)
    params = urlencode(
        {
            "template": "08-accountability-defense-appeal.yml",
            "title": f"[APPEAL-DEFENSE] ثبت دفاعیه و اعتراض مستند به کسورات کارنامه پاسخگویی (@{clean_login})",
            "target_profile_login": clean_login,
            "citizen_id": clean_cid,
            "contested_incident_ids": ", ".join(unique_ids),
        }
    )
    return f"https://github.com/{GITHUB_ORG}/{HUB_REPO}/issues/new?{params}"


def normalize_appeals_records(appeals_doc):
    if not isinstance(appeals_doc, dict):
        return []
    raw = appeals_doc.get("appeals", {})
    if isinstance(raw, dict):
        items = []
        for aid, rec in raw.items():
            if isinstance(rec, dict):
                copy = dict(rec)
                copy.setdefault("appeal_id", aid)
                items.append(copy)
        return items
    if isinstance(raw, list):
        return [dict(r) for r in raw if isinstance(r, dict)]
    return []


def filter_verified_appeals_for_owner(appeals_doc, owner_login, owned_incident_ids):
    clean_owner = normalize_github_login(owner_login).lower()
    if not clean_owner:
        return []
    owned_set = {str(i).strip().upper() for i in (owned_incident_ids or []) if str(i).strip()}
    matched = []
    for rec in normalize_appeals_records(appeals_doc):
        rec_owner = normalize_github_login(rec.get("profile_owner_login")).lower()
        if rec_owner != clean_owner:
            continue
        submitter = normalize_github_login(rec.get("submitted_by_github_login")).lower()
        if submitter and submitter != clean_owner:
            continue
        rec_inc_ids = [
            str(x).strip().upper()
            for x in (rec.get("incident_ids") or ([rec.get("incident_id")] if rec.get("incident_id") else []))
            if str(x).strip()
        ]
        if owned_set and rec_inc_ids and not (set(rec_inc_ids) & owned_set):
            continue
        matched.append(rec)
    matched.sort(key=lambda r: (str(r.get("submitted_at_utc") or ""), str(r.get("appeal_id") or "")), reverse=True)
    return matched


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path, obj):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_md(path, text):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def is_valid_citizen_id(citizen_id):
    cid = str(citizen_id or "").strip().upper()
    return bool(VALID_CITIZEN_ID_RE.fullmatch(cid)) and cid.upper() != "HM-0000000"


def normalize_github_login(login):
    return str(login or "").strip().lstrip("@").strip()


def format_xp_mathjax(value, show_plus=True):
    """GitHub-native MathJax green/red XP formatting (GitHub strips HTML inline styles)."""
    num = round(float(value or 0.0), 1)
    if num > 0:
        sign = "+" if show_plus else ""
        return f"$\\color{{#16a34a}}{{\\textbf{{{sign}{num:,.1f}\\ XP}}}}$"
    if num < 0:
        return f"$\\color{{#dc2626}}{{\\textbf{{-{abs(num):,.1f}\\ XP}}}}$"
    return "$\\color{#64748b}{\\textbf{0.0\\ XP}}$"


def build_net_xp_badge(net_xp):
    """Green/Red Shields.io SVG net-balance badge for profile headers."""
    num = round(float(net_xp or 0.0), 1)
    if num < 0:
        color = "dc2626"
        val_txt = f"-{abs(num):,.1f} XP"
    elif num > 0:
        color = "16a34a"
        val_txt = f"+{num:,.1f} XP"
    else:
        color = "64748b"
        val_txt = "0.0 XP"
    encoded = quote(val_txt.replace("-", "--"), safe="")
    return f"![Net XP Balance](https://img.shields.io/badge/Net_XP-{encoded}-{color}?style=for-the-badge)"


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


def reconcile_accountability_remediations(completions_doc, accountability_doc, dispatch_state_doc=None):
    """
    Deterministic 75% Self-Remediation & Peer-Remediation Reconciliation (`GOV-PROTO-2026-001`):
    Inspects verified completions with `has_regression_test: true` (and `ci_passed != False`)
    against `ledger/accountability-log.json` and `ledger/forensic-bug-dispatch-state.json`:
      - Same author (`merged_pr_author.lower() == attributed_author.lower()`) with regression test & passing CI:
          -> `remediation_status = "SELF_REMEDIATED"`, `self_remediated = True`,
             `effective_penalty_xp = round(base_escalated_penalty_xp * 0.25, 1)`, `forgiven_xp` recorded.
      - Different contributor:
          -> `remediation_status = "REMEDIATED_BY_PEER"`, `self_remediated = False`,
             original author's full historical penalty preserved (`forgiven_xp = 0.0`).
    """
    records = (accountability_doc or {}).get("records") or []
    completions = (completions_doc or {}).get("completions") or []
    dispatched = (dispatch_state_doc or {}).get("dispatched") or {}
    if not records or not completions:
        return {"changed": False, "self_remediated": 0, "peer_remediated": 0, "transitions": []}

    changed = False
    self_count = 0
    peer_count = 0
    transitions = []

    for comp in completions:
        if not isinstance(comp, dict):
            continue
        pr_author = normalize_github_login(comp.get("github"))
        task_uid = str(comp.get("task_uid") or "").strip().upper()
        if not pr_author or not task_uid:
            continue

        has_reg_test = bool(comp.get("has_regression_test"))
        ci_passed = comp.get("ci_passed", True) is not False
        comp_repo = _normalize_repo_slug_lower(comp.get("target_repo"))
        d_entry = dispatched.get(task_uid) if isinstance(dispatched, dict) else None
        finding_id = str(
            comp.get("finding_id")
            or (d_entry.get("finding_id") if isinstance(d_entry, dict) else "")
            or extract_finding_id_from_task_uid(task_uid)
        ).strip().upper()
        d_repo = _normalize_repo_slug_lower(
            (d_entry.get("target_repo") if isinstance(d_entry, dict) else "") or comp_repo
        )
        explicit_inc_ids = {
            str(x).strip().upper()
            for x in (
                (comp.get("incident_ids") or [])
                + (d_entry.get("incident_ids") if isinstance(d_entry, dict) and isinstance(d_entry.get("incident_ids"), list) else [])
            )
            if str(x).strip()
        }

        for rec in records:
            rec_inc_id = str(rec.get("incident_id") or "").strip().upper()
            rec_uid = str(rec.get("task_uid") or "").strip().upper()
            rec_finding = str(rec.get("finding_id") or "").strip().upper()
            rec_repo = _normalize_repo_slug_lower(rec.get("pilot_repo") or rec.get("repository"))

            matched = False
            if rec_inc_id and rec_inc_id in explicit_inc_ids:
                matched = True
            elif rec_uid and rec_uid == task_uid:
                matched = True
            elif finding_id and rec_finding == finding_id and d_repo and rec_repo == d_repo:
                matched = True

            if not matched:
                continue

            attributed = normalize_github_login((rec.get("responsible_author") or {}).get("github_login"))
            if not attributed:
                continue

            pen = compute_effective_incident_penalties(rec)
            base_escalated = pen["base_escalated_penalty_xp"]
            forgiveness_pct = float(rec.get("self_remediation_forgiveness_pct", 75) or 75)
            prev_status = str(rec.get("remediation_status") or "").strip().upper()
            same_author = pr_author.lower() == attributed.lower()

            if same_author:
                if not has_reg_test or not ci_passed:
                    continue
                eff_pen = round(base_escalated * (1.0 - forgiveness_pct / 100.0), 1)
                forgiven = round(abs(base_escalated - eff_pen), 1)
                already = (
                    prev_status == "SELF_REMEDIATED"
                    and bool(rec.get("self_remediated"))
                    and round(float(rec.get("effective_penalty_xp", 0.0)), 1) == eff_pen
                    and round(float(rec.get("forgiven_xp", 0.0)), 1) == forgiven
                )
                rec["remediation_status"] = "SELF_REMEDIATED"
                rec["self_remediated"] = True
                rec["base_escalated_penalty_xp"] = base_escalated
                rec["effective_penalty_xp"] = eff_pen
                rec["forgiven_xp"] = forgiven
                rec["remediated_by"] = f"@{pr_author}"
                rec["remediated_task_uid"] = task_uid
                if comp.get("pr_url"):
                    rec["remediated_pr_url"] = comp["pr_url"]
                if comp.get("merged_at"):
                    rec["remediated_at"] = comp["merged_at"]
                rec["regression_test_verified"] = True
                rec["ci_passed_verified"] = True
                if not already:
                    changed = True
                    self_count += 1
                    transitions.append({
                        "incident_id": rec.get("incident_id"),
                        "remediation_status": "SELF_REMEDIATED",
                        "forgiven_xp": forgiven,
                        "effective_penalty_xp": eff_pen,
                    })
            else:
                if prev_status == "SELF_REMEDIATED" or bool(rec.get("self_remediated")):
                    continue
                if not has_reg_test and not comp.get("pr_url"):
                    continue
                already = (
                    prev_status == "REMEDIATED_BY_PEER"
                    and not bool(rec.get("self_remediated"))
                    and round(float(rec.get("effective_penalty_xp", 0.0)), 1) == base_escalated
                )
                rec["remediation_status"] = "REMEDIATED_BY_PEER"
                rec["self_remediated"] = False
                rec["base_escalated_penalty_xp"] = base_escalated
                rec["effective_penalty_xp"] = base_escalated
                rec["forgiven_xp"] = 0.0
                rec["remediated_by"] = f"@{pr_author}"
                rec["remediated_task_uid"] = task_uid
                if comp.get("pr_url"):
                    rec["remediated_pr_url"] = comp["pr_url"]
                if comp.get("merged_at"):
                    rec["remediated_at"] = comp["merged_at"]
                rec["regression_test_verified"] = has_reg_test
                rec["ci_passed_verified"] = ci_passed
                if not already:
                    changed = True
                    peer_count += 1
                    transitions.append({
                        "incident_id": rec.get("incident_id"),
                        "remediation_status": "REMEDIATED_BY_PEER",
                        "forgiven_xp": 0.0,
                        "effective_penalty_xp": base_escalated,
                    })

    return {
        "changed": changed,
        "self_remediated": self_count,
        "peer_remediated": peer_count,
        "transitions": transitions,
    }


def resolve_tier_badge(total_xp):
    xp = float(total_xp or 0.0)
    if xp < 0:
        return ("⚠️ Remediation Required / نیازمند جبران", "Remediation_Required", "DC2626")
    if xp >= 150000:
        return ("🔱 Sovereign Multiverse Architect / معمار حاکم متاورس", "L7_Sovereign_Multiverse_Architect", "B91C1C")
    if xp >= 75000:
        return ("👑 Principal Ecosystem Fellow / هموند ارشد اکوسیستم", "L6_Principal_Fellow", "9333EA")
    if xp >= 30000:
        return ("🌌 Distinguished Systems Architect / معمار ممتاز سیستم‌ها", "L5_Distinguished_Architect", "0284C7")
    if xp >= 10000:
        return ("🏛️ Grand Architect / معمار ارشد", "L4_Grand_Architect", "FFB300")
    if xp >= 4000:
        return ("⚡ Principal Engineer / مهندس راهبر", "L3_Principal", "7E57C2")
    if xp >= 1200:
        return ("🛡️ Senior Builder / توسعه‌دهنده ارشد", "L2_Senior", "00897B")
    return ("🚀 Open-Source Pioneer / پیشگام متن‌باز", "L1_Pioneer", "1E88E5")


def resolve_level_progress(total_xp):
    raw_xp = float(total_xp or 0.0)
    xp = max(0.0, raw_xp)
    tier_label, tier_slug, _ = resolve_tier_badge(raw_xp)
    if raw_xp >= 150000:
        return {
            "developer_level": tier_label,
            "tier_slug": tier_slug,
            "next_level_label": "Uncapped Apex Tier (Sovereign Multiverse Architect · 150,000+ XP)",
            "next_level_xp_threshold": 150000,
            "xp_to_next_level": 0.0,
            "progress_ratio": 1.0,
        }
    if raw_xp >= 75000:
        return {
            "developer_level": tier_label,
            "tier_slug": tier_slug,
            "next_level_label": "🔱 Sovereign Multiverse Architect / معمار حاکم متاورس",
            "next_level_xp_threshold": 150000,
            "xp_to_next_level": round(150000.0 - raw_xp, 1),
            "progress_ratio": min(1.0, max(0.0, (raw_xp - 75000.0) / 75000.0)),
        }
    if raw_xp >= 30000:
        return {
            "developer_level": tier_label,
            "tier_slug": tier_slug,
            "next_level_label": "👑 Principal Ecosystem Fellow / هموند ارشد اکوسیستم",
            "next_level_xp_threshold": 75000,
            "xp_to_next_level": round(75000.0 - raw_xp, 1),
            "progress_ratio": min(1.0, max(0.0, (raw_xp - 30000.0) / 45000.0)),
        }
    if raw_xp >= 10000:
        return {
            "developer_level": tier_label,
            "tier_slug": tier_slug,
            "next_level_label": "🌌 Distinguished Systems Architect / معمار ممتاز سیستم‌ها",
            "next_level_xp_threshold": 30000,
            "xp_to_next_level": round(30000.0 - raw_xp, 1),
            "progress_ratio": min(1.0, max(0.0, (raw_xp - 10000.0) / 20000.0)),
        }
    if raw_xp >= 4000:
        return {
            "developer_level": tier_label,
            "tier_slug": tier_slug,
            "next_level_label": "🏛️ Grand Architect / معمار ارشد",
            "next_level_xp_threshold": 10000,
            "xp_to_next_level": round(10000.0 - raw_xp, 1),
            "progress_ratio": min(1.0, max(0.0, (raw_xp - 4000.0) / 6000.0)),
        }
    if raw_xp >= 1200:
        return {
            "developer_level": tier_label,
            "tier_slug": tier_slug,
            "next_level_label": "⚡ Principal Engineer / مهندس راهبر",
            "next_level_xp_threshold": 4000,
            "xp_to_next_level": round(4000.0 - raw_xp, 1),
            "progress_ratio": min(1.0, max(0.0, (raw_xp - 1200.0) / 2800.0)),
        }
    return {
        "developer_level": tier_label,
        "tier_slug": tier_slug,
        "next_level_label": "🛡️ Senior Builder / توسعه‌دهنده ارشد",
        "next_level_xp_threshold": 1200,
        "xp_to_next_level": round(1200.0 - raw_xp, 1),
        "progress_ratio": min(1.0, max(0.0, xp / 1200.0)),
    }


def build_resume_url(citizen_id, org_name=GITHUB_ORG, hub_repo=HUB_REPO):
    cid = str(citizen_id or "").strip().upper()
    if is_valid_citizen_id(cid):
        return f"https://github.com/{org_name}/{hub_repo}/blob/main/contributors/profiles/{cid}.md"
    return f"https://github.com/{org_name}/{hub_repo}#readme"


def build_profile_rel_path(citizen_id, github_login, is_unclaimed=False, prefix="contributors/profiles"):
    """Flat 1-account-1-profile layout directly under contributors/profiles/."""
    if not is_unclaimed and is_valid_citizen_id(citizen_id):
        return f"{prefix}/{str(citizen_id).strip().upper()}.md"
    login = normalize_github_login(github_login) or "unknown"
    return f"{prefix}/{login}.md"


def build_profile_url(citizen_id, github_login, is_unclaimed=False, org_name=GITHUB_ORG, hub_repo=HUB_REPO):
    rel = build_profile_rel_path(citizen_id, github_login, is_unclaimed=is_unclaimed)
    return f"https://github.com/{org_name}/{hub_repo}/blob/main/{rel}"


def build_xp_delivery_id(repo_slug, pr_or_issue_url, task_uid):
    clean_repo = re.sub(r"^WORLD-OF-METARANG/", "", str(repo_slug or "task-hub"), flags=re.IGNORECASE).strip()
    m = re.search(r"/(pull|issues)/(\d+)", str(pr_or_issue_url or ""), flags=re.IGNORECASE)
    if m:
        kind = "pr" if m.group(1).lower() == "pull" else "issue"
        event_part = f"{kind}-{m.group(2)}"
    else:
        event_part = "pr-0"
    return f"{clean_repo}:{event_part}:{str(task_uid or 'UNKNOWN').strip().upper()}"


def auto_claim_unclaimed_contributors(
    completions_doc,
    historical_doc,
    accountability_doc,
    profiles_dir="contributors/profiles",
    extra_bindings=None,
    supervisor_doc=None,
    catalog_doc=None,
):
    """
    Deterministic Auto-Claim Hook (`MR-DEEP-HISTORICAL-TASKS-AND-PROFILES-41REPOS`):
    Maps every verified `@github_login` with a valid `Citizen-ID: HM-XXXXXXX` in
    `verified-completions.json` (plus optional `extra_bindings`) onto matching unclaimed
    records in `historical-deliveries.json`, `accountability-log.json`,
    `supervisor-reviews.json`, and `historical-tasks-catalog.json`, and deletes
    any stale `contributors/profiles/<github_login>.md` (and legacy `unclaimed/<login>.md`).
    """
    login_to_cid = {}
    for c in (completions_doc or {}).get("completions", []):
        cid = str(c.get("citizen_id") or "").strip().upper()
        gh = normalize_github_login(c.get("github"))
        if gh and is_valid_citizen_id(cid):
            login_to_cid[gh.lower()] = cid

    for gh, cid in (extra_bindings or {}).items():
        clean_gh = normalize_github_login(gh)
        clean_cid = str(cid or "").strip().upper()
        if clean_gh and is_valid_citizen_id(clean_cid):
            login_to_cid[clean_gh.lower()] = clean_cid

    migrated_logins = set()
    hist_changed = False
    acc_changed = False
    sup_changed = False
    cat_changed = False

    for d in (historical_doc or {}).get("deliveries", []):
        gh = normalize_github_login(d.get("github"))
        if not gh:
            continue
        bound_cid = login_to_cid.get(gh.lower())
        if bound_cid and not is_valid_citizen_id(d.get("citizen_id")):
            d["citizen_id"] = bound_cid
            migrated_logins.add((gh, bound_cid))
            hist_changed = True

    for r in (accountability_doc or {}).get("records", []):
        author = r.get("responsible_author") or {}
        agh = normalize_github_login(author.get("github_login"))
        if agh and agh.lower() in login_to_cid and not is_valid_citizen_id(author.get("citizen_id")):
            author["citizen_id"] = login_to_cid[agh.lower()]
            migrated_logins.add((agh, login_to_cid[agh.lower()]))
            acc_changed = True
        pm = r.get("preview_miss_reviewer") or {}
        pgh = normalize_github_login(pm.get("github_login"))
        if pgh and pgh.lower() in login_to_cid and not is_valid_citizen_id(pm.get("citizen_id")):
            pm["citizen_id"] = login_to_cid[pgh.lower()]
            migrated_logins.add((pgh, login_to_cid[pgh.lower()]))
            acc_changed = True

    for sr in (supervisor_doc or {}).get("reviews", []):
        rgh = normalize_github_login(sr.get("reviewer_login"))
        if rgh and rgh.lower() in login_to_cid and not is_valid_citizen_id(sr.get("citizen_id")):
            sr["citizen_id"] = login_to_cid[rgh.lower()]
            migrated_logins.add((rgh, login_to_cid[rgh.lower()]))
            sup_changed = True

    for t in (catalog_doc or {}).get("tasks", []):
        for c in t.get("contributors") or []:
            gh = normalize_github_login(c.get("github"))
            if gh and gh.lower() in login_to_cid and not is_valid_citizen_id(c.get("citizen_id")):
                c["citizen_id"] = login_to_cid[gh.lower()]
                migrated_logins.add((gh, login_to_cid[gh.lower()]))
                cat_changed = True
        for sr in t.get("supervisor_reviews") or []:
            rgh = normalize_github_login(sr.get("reviewer_login"))
            if rgh and rgh.lower() in login_to_cid and not is_valid_citizen_id(sr.get("citizen_id")):
                sr["citizen_id"] = login_to_cid[rgh.lower()]
                migrated_logins.add((rgh, login_to_cid[rgh.lower()]))
                cat_changed = True

    removed_files = []
    # Remove flat unclaimed `contributors/profiles/<login>.md` once bound to HM-XXXXXXX
    if os.path.isdir(profiles_dir):
        for fname in sorted(os.listdir(profiles_dir)):
            if not fname.endswith(".md"):
                continue
            stem = fname[:-3]
            if is_valid_citizen_id(stem) or stem.upper().startswith("TEMPLATE"):
                continue
            if stem.lower() in login_to_cid:
                full_p = os.path.join(profiles_dir, fname)
                if os.path.isfile(full_p):
                    os.remove(full_p)
                    removed_files.append(full_p)

    # Also purge any legacy `contributors/profiles/unclaimed/<login>.md` if present
    unclaimed_dir = os.path.join(profiles_dir, "unclaimed")
    if os.path.isdir(unclaimed_dir):
        for fname in sorted(os.listdir(unclaimed_dir)):
            if not fname.endswith(".md"):
                continue
            login_stem = fname[:-3]
            if login_stem.lower() in login_to_cid:
                full_p = os.path.join(unclaimed_dir, fname)
                os.remove(full_p)
                removed_files.append(full_p)

    return {
        "login_to_cid": login_to_cid,
        "migrated": sorted(migrated_logins),
        "hist_changed": hist_changed,
        "acc_changed": acc_changed,
        "sup_changed": sup_changed,
        "cat_changed": cat_changed,
        "removed_unclaimed_files": removed_files,
    }


def load_citizen_roster_map(path="schema/citizen-roster.json"):
    """Loads privacy-safe citizen-roster.json keyed by lowercase github_login (zero PII)."""
    if not path or not os.path.exists(path):
        return {}
    try:
        doc = load_json(path)
    except Exception:
        return {}
    out = {}
    for entry in doc.get("citizens") or []:
        if not isinstance(entry, dict):
            continue
        gh = normalize_github_login(entry.get("github_login")).lower()
        if gh:
            out[gh] = entry
    return out


def resolve_unclaimed_identity_label(github_login, roster_map=None):
    """Returns clean unclaimed identity label without repeating @handle (never renames profile files)."""
    gh_lower = normalize_github_login(github_login).lower()
    if roster_map and gh_lower in roster_map:
        entry = roster_map[gh_lower] or {}
        status = str(entry.get("status") or entry.get("claim_status") or "").strip().upper()
        if status == "VERIFIED_INTERNAL_PENDING_HM" or not entry.get("citizen_id"):
            return "🆔 Internal Team · Pending HM"
        return "🆔 Roster Verified · Pending Claim"
    return "🆔 Open-Source Contributor"


def compute_contributor_kpi(st):
    """
    Option B (`MR-PATH1-STEP4B`) — Eliminates misleading `KPI: 0.0/100`:
      - When live AI-evaluated completions exist (`kpi_scores` non-empty):
          returns ("AI-KPI", round(mean(kpi_scores), 1))
      - When live_tasks == 0:
          computes a deterministic, evidence-backed ("Hist-KPI", XX.X) in [35.0, 98.0]
          from verified HT-* PR review discipline, architectural tier depth (L3/L4),
          defect-free supervisor reviews, and code-health incident record.
    """
    live_scores = [float(x) for x in (st.get("kpi_scores") or []) if x is not None]
    if st.get("completed") and live_scores:
        return ("AI-KPI", round(sum(live_scores) / len(live_scores), 1))

    hist = list(st.get("historical_deliveries") or [])
    total_h = len(hist)
    ht_uids = st.get("historical_task_uids") or set()
    ht_denom = max(len(ht_uids) or total_h, 5)

    pr_count = sum(1 for d in hist if str(d.get("delivery_mode") or "merged_pr").lower() != "direct_push")
    pr_ratio = (pr_count / total_h) if total_h > 0 else 0.5
    high_tier_count = sum(1 for d in hist if str(d.get("tier") or "").upper() in ("L3", "L4"))
    high_tier_ratio = (high_tier_count / total_h) if total_h > 0 else 0.0

    sup_reviews = list(st.get("supervisor_reviews") or [])
    sup_awarded = sum(1 for r in sup_reviews if str(r.get("status") or "").upper() == "AWARDED_DEFECT_FREE")

    sev_weights = {"CRITICAL": 3.0, "HIGH": 1.5, "MEDIUM": 0.75}
    weighted_faults = 0.0
    for inc in st.get("accountability_incidents") or []:
        if str(inc.get("calibration_reason") or "").strip().upper() == "EXCLUDED_MIGRATION_BOOTSTRAP_OR_MERGE_COMMIT":
            continue
        sev = str(inc.get("severity") or "MEDIUM").upper()
        w = sev_weights.get(sev, 0.75)
        remed_u = str(inc.get("remediation_status") or "").strip().upper()
        if remed_u == "SELF_REMEDIATED" or inc.get("self_remediated"):
            w *= 0.25
        weighted_faults += w

    incident_penalty = min(45.0, (weighted_faults / ht_denom) * 100.0)
    base = (72.0 + 16.0 * pr_ratio) if total_h > 0 else 70.0
    tier_bonus = min(6.0, 8.0 * high_tier_ratio)
    sup_bonus = min(4.0, 0.5 * sup_awarded)
    hist_score = round(max(35.0, min(98.0, base + tier_bonus + sup_bonus - incident_penalty)), 1)
    return ("Hist-KPI", hist_score)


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


def _extract_pr_key(repo_slug, pr_url=None, pr_number=None):
    clean_repo = re.sub(r"^WORLD-OF-METARANG/", "", str(repo_slug or ""), flags=re.IGNORECASE).strip().lower()
    if pr_number is not None:
        return (clean_repo, int(pr_number))
    m = re.search(r"/pull/(\d+)", str(pr_url or ""), flags=re.IGNORECASE)
    if m:
        return (clean_repo, int(m.group(1)))
    return None


def compute_dual_ledger_stats(
    completions_doc,
    historical_doc=None,
    accountability_doc=None,
    registry=None,
    appeals_doc=None,
    supervisor_doc=None,
):
    """
    Aggregates:
      Net XP = Live Task-Hub XP
             + Historical-Verified Task XP (deduplicated against live PRs, multi-author share_pct)
             + Supervisor/Arbiter Review XP (20% defect-free PR credit; 0 XP if faulty)
             - Active Accountability Penalties (author incidents + 33% Preview Miss)
    Strictly NO zero floor: negative net balances are preserved and sorted verbatim.
    """
    repo_branch_map = {}
    for r in (registry or {}).get("repositories", []):
        r_slug = str(r.get("name") or r.get("repo_slug") or "").strip().lower()
        r_br = str(r.get("science_branch") or "").strip()
        if r_slug and r_br:
            repo_branch_map[r_slug] = r_br

    # Resolve known github_login -> HM-XXXXXXX map from verified completions
    login_to_cid = {}
    live_pr_keys = set()
    for c in (completions_doc or {}).get("completions", []):
        cid = str(c.get("citizen_id") or "").strip().upper()
        gh = normalize_github_login(c.get("github"))
        if gh and is_valid_citizen_id(cid):
            login_to_cid[gh.lower()] = cid
        pk = _extract_pr_key(c.get("target_repo"), c.get("pr_url"))
        if pk:
            live_pr_keys.add(pk)

    def resolve_profile_identity(citizen_id, github_login):
        gh = normalize_github_login(github_login)
        cid = str(citizen_id or "").strip().upper()
        if not is_valid_citizen_id(cid) and gh and gh.lower() in login_to_cid:
            cid = login_to_cid[gh.lower()]
        if is_valid_citizen_id(cid):
            return cid, cid, gh, False
        key = f"unclaimed:{(gh or 'unknown').lower()}"
        return key, "PENDING_CITIZEN_ID", gh or "unknown", True

    contrib_stats = {}

    def get_bucket(profile_key, cid, gh, is_unclaimed):
        if profile_key not in contrib_stats:
            contrib_stats[profile_key] = {
                "profile_key": profile_key,
                "citizen_id": cid,
                "github": gh,
                "is_unclaimed": is_unclaimed,
                "live_xp": 0.0,
                "historical_xp": 0.0,
                "supervisor_xp": 0.0,
                "penalty_xp": 0.0,
                "author_penalty_xp": 0.0,
                "preview_miss_xp": 0.0,
                "total_xp": 0.0,
                "kpi_scores": [],
                "branches": defaultdict(float),
                "completed": [],
                "unique_live_task_uids": set(),
                "historical_deliveries": [],
                "historical_task_uids": set(),
                "supervisor_reviews": [],
                "accountability_incidents": [],
                "preview_miss_records": [],
                "accountability_appeals": [],
                "repos_touched": set(),
            }
        st = contrib_stats[profile_key]
        if gh and (not st["github"] or st["github"] == "unknown"):
            st["github"] = gh
        return st

    branch_top = defaultdict(lambda: defaultdict(float))

    # 1. Live Task-Hub Verified Completions
    for c in (completions_doc or {}).get("completions", []):
        pkey, cid, gh, is_unclaimed = resolve_profile_identity(c.get("citizen_id"), c.get("github"))
        st = get_bucket(pkey, cid, gh, is_unclaimed)
        xp = round(float(c.get("final_score", 0.0)), 1)
        st["live_xp"] = round(st["live_xp"] + xp, 1)
        st["kpi_scores"].append(float(c.get("reliability_100", 85)))
        c_uid = str(c.get("task_uid") or "").strip().upper()
        if c_uid:
            st["unique_live_task_uids"].add(c_uid)
        c_repo = str(c.get("target_repo", "")).strip().lower()
        if c_repo:
            st["repos_touched"].add(c_repo)
        br = repo_branch_map.get(c_repo) or c.get("science_branch") or "backend-distributed"
        st["branches"][br] = round(st["branches"][br] + xp, 1)
        st["completed"].append(c)
        branch_top[br][pkey] = round(branch_top[br][pkey] + xp, 1)

    # 2. Historical-Verified Deliveries (strictly deduplicated against live PRs)
    deduplicated_historical_count = 0
    for d in (historical_doc or {}).get("deliveries", []):
        pk = _extract_pr_key(d.get("target_repo"), d.get("pr_url"), d.get("pr_number"))
        if pk and pk in live_pr_keys:
            deduplicated_historical_count += 1
            continue
        pkey, cid, gh, is_unclaimed = resolve_profile_identity(d.get("citizen_id"), d.get("github"))
        st = get_bucket(pkey, cid, gh, is_unclaimed)
        mode = str(d.get("delivery_mode") or "merged_pr").lower()
        if "awarded_xp" in d and "base_xp" in d:
            base_xp = round(float(d["base_xp"]), 1)
            mult = float(d.get("delivery_multiplier", 0.5 if mode == "direct_push" else 1.0))
            awarded_xp = round(float(d["awarded_xp"]), 1)
        else:
            base_xp, mult, awarded_xp = compute_historical_award(d.get("tier", "L1"), mode)
        enriched = dict(d)
        enriched["citizen_id"] = cid
        enriched["base_xp"] = base_xp
        enriched["delivery_multiplier"] = mult
        enriched["awarded_xp"] = awarded_xp

        st["historical_xp"] = round(st["historical_xp"] + awarded_xp, 1)
        d_repo = str(d.get("target_repo", "")).strip().lower()
        if d_repo:
            st["repos_touched"].add(d_repo)
        ht_uid = str(d.get("historical_task_uid") or d.get("delivery_uid") or "").strip()
        if ht_uid:
            st["historical_task_uids"].add(ht_uid)
        br = repo_branch_map.get(d_repo) or d.get("science_branch") or "frontend-engineering"
        st["branches"][br] = round(st["branches"][br] + awarded_xp, 1)
        st["historical_deliveries"].append(enriched)
        branch_top[br][pkey] = round(branch_top[br][pkey] + awarded_xp, 1)

    # 2b. Supervisor & Human Final Code Arbiter Review Credit (+20%)
    for sr in (supervisor_doc or {}).get("reviews", []):
        rgh = normalize_github_login(sr.get("reviewer_login"))
        if not rgh:
            continue
        pkey, cid, gh, is_unclaimed = resolve_profile_identity(sr.get("citizen_id"), rgh)
        st = get_bucket(pkey, cid, gh, is_unclaimed)
        awarded_sup = round(float(sr.get("awarded_xp", 0.0)), 1)
        if str(sr.get("status") or "").upper() != "AWARDED_DEFECT_FREE":
            awarded_sup = 0.0
        enriched_sr = dict(sr)
        enriched_sr["citizen_id"] = cid
        enriched_sr["awarded_xp"] = awarded_sup
        st["supervisor_reviews"].append(enriched_sr)
        if awarded_sup > 0.0:
            st["supervisor_xp"] = round(st["supervisor_xp"] + awarded_sup, 1)
            s_repo = str(sr.get("target_repo", "")).strip().lower()
            if s_repo:
                st["repos_touched"].add(s_repo)
            br = repo_branch_map.get(s_repo) or sr.get("science_branch") or "devops-cybersecurity"
            st["branches"][br] = round(st["branches"][br] + awarded_sup, 1)
            branch_top[br][pkey] = round(branch_top[br][pkey] + awarded_sup, 1)

    # 3. Accountability Incidents & 33% Preview Miss Penalties
    for rec in (accountability_doc or {}).get("records", []):
        pen = compute_effective_incident_penalties(rec)
        repo_slug = re.sub(r"^WORLD-OF-METARANG/", "", str(rec.get("pilot_repo") or rec.get("repository") or ""), flags=re.IGNORECASE).strip().lower()
        br = repo_branch_map.get(repo_slug) or "devops-cybersecurity"

        author = rec.get("responsible_author") or {}
        if author.get("github_login") or is_valid_citizen_id(author.get("citizen_id")):
            pkey, cid, gh, is_unclaimed = resolve_profile_identity(author.get("citizen_id"), author.get("github_login"))
            st = get_bucket(pkey, cid, gh, is_unclaimed)
            st["author_penalty_xp"] = round(st["author_penalty_xp"] + pen["active_author_xp"], 1)
            st["penalty_xp"] = round(st["penalty_xp"] + pen["active_author_xp"], 1)
            if repo_slug:
                st["repos_touched"].add(repo_slug)
            st["branches"][br] = round(st["branches"][br] + pen["active_author_xp"], 1)
            branch_top[br][pkey] = round(branch_top[br][pkey] + pen["active_author_xp"], 1)
            inc_copy = dict(rec)
            inc_copy["active_xp_penalty"] = pen["active_author_xp"]
            st["accountability_incidents"].append(inc_copy)

        if pen["preview_miss_applicable"]:
            pm = rec.get("preview_miss_reviewer") or {}
            pkey, cid, gh, is_unclaimed = resolve_profile_identity(pm.get("citizen_id"), pm.get("github_login"))
            st = get_bucket(pkey, cid, gh, is_unclaimed)
            st["preview_miss_xp"] = round(st["preview_miss_xp"] + pen["preview_miss_xp"], 1)
            st["penalty_xp"] = round(st["penalty_xp"] + pen["preview_miss_xp"], 1)
            if repo_slug:
                st["repos_touched"].add(repo_slug)
            st["branches"][br] = round(st["branches"][br] + pen["preview_miss_xp"], 1)
            branch_top[br][pkey] = round(branch_top[br][pkey] + pen["preview_miss_xp"], 1)
            pm_copy = dict(rec)
            pm_copy["preview_miss_xp"] = pen["preview_miss_xp"]
            st["preview_miss_records"].append(pm_copy)

    # 4. Attach owner-verified Specialist Defense & Penalty Appeals
    if appeals_doc:
        for st in contrib_stats.values():
            owned_ids = [
                r.get("incident_id")
                for r in (st["accountability_incidents"] + st["preview_miss_records"])
                if r.get("incident_id")
            ]
            if owned_ids:
                st["accountability_appeals"] = filter_verified_appeals_for_owner(
                    appeals_doc, st["github"], owned_ids
                )

    # 5. Final Net XP (NO zero floor!)
    for st in contrib_stats.values():
        st["total_xp"] = round(
            st["live_xp"] + st["historical_xp"] + st["supervisor_xp"] + st["penalty_xp"],
            1,
        )

    ranked = sorted(
        contrib_stats.values(),
        key=lambda x: (-float(x["total_xp"]), x["github"].lower(), x["profile_key"]),
    )
    return {
        "contrib_stats": contrib_stats,
        "ranked": ranked,
        "branch_top": branch_top,
        "repo_branch_map": repo_branch_map,
        "deduplicated_historical_count": deduplicated_historical_count,
    }


def build_xp_award_payload_for_completion(completion, contrib_stats, ranked, branch_titles, tasks_by_uid=None):
    cid = str(completion.get("citizen_id", "HM-PENDING")).strip().upper()
    st = contrib_stats[cid]
    rank_idx = next((idx for idx, item in enumerate(ranked, start=1) if str(item.get("citizen_id", "")).upper() == cid), len(ranked) or 1)
    total_xp = round(float(st["total_xp"]), 1)
    prog = resolve_level_progress(total_xp)

    repo_slug = str(completion.get("target_repo", "task-hub")).strip()
    task_uid = str(completion.get("task_uid", "UNKNOWN")).strip().upper()
    branch_id = str(completion.get("science_branch", "devops-cybersecurity")).strip()
    br_info = branch_titles.get(branch_id, {"fa": branch_id, "en": branch_id})
    pr_or_issue_url = str(completion.get("pr_url") or completion.get("issue_url") or f"https://github.com/{GITHUB_ORG}/{repo_slug}").strip()
    task_meta = (tasks_by_uid or {}).get(task_uid, {})
    activity_title = str(completion.get("activity_title") or task_meta.get("title") or f"{task_uid} ({repo_slug})").strip()
    rel = completion.get("reliability_100", 95)
    rounds = completion.get("review_rounds", 0)

    return {
        "schema_version": "1.1.0",
        "delivery_id": build_xp_delivery_id(repo_slug, pr_or_issue_url, task_uid),
        "event_source": "resume_rebuild",
        "repo_slug": repo_slug,
        "task_uid": task_uid,
        "activity_title": activity_title,
        "xp_awarded": round(float(completion.get("final_score", 0.0)), 1),
        "base_score": round(float(completion.get("base_score", 0.0)), 1),
        "q_exec": round(float(completion.get("q_exec", 1.0)), 2),
        "gamma_multiplier": round(float(completion.get("gamma_multiplier", 1.0)), 2),
        "review_quality_note": f"{rounds} دور اصلاح · اعتبار {rel}/100",
        "github_login": str(completion.get("github") or st.get("github") or "contributor").lstrip("@"),
        "citizen_id": cid,
        "total_xp": total_xp,
        "developer_level": prog["developer_level"],
        "tier_slug": prog["tier_slug"],
        "leaderboard_rank": int(rank_idx),
        "total_contributors": int(len(ranked)),
        "next_level_label": prog["next_level_label"],
        "next_level_xp_threshold": prog["next_level_xp_threshold"],
        "xp_to_next_level": prog["xp_to_next_level"],
        "progress_ratio": prog["progress_ratio"],
        "delivered_tasks_count": int(
            len(
                st.get("unique_live_task_uids")
                or {str(c.get("task_uid") or "").strip().upper() for c in st.get("completed") or [] if c.get("task_uid")}
            )
            or len(st["completed"])
        ),
        "delivered_prs_count": int(len(st["completed"])),
        "science_branch": branch_id,
        "science_branch_fa": br_info["fa"],
        "science_branch_en": br_info["en"],
        "branch_xp": round(float(st["branches"].get(branch_id, 0.0)), 1),
        "resume_url": build_resume_url(cid),
        "pr_or_issue_url": pr_or_issue_url,
    }


def sign_xp_award_payload(raw_body_bytes, secret, timestamp=None):
    ts_str = str(int(time.time()) if timestamp is None else int(timestamp))
    signing_input = ts_str.encode("utf-8") + b"." + raw_body_bytes
    digest = hmac.new(str(secret).encode("utf-8"), signing_input, hashlib.sha256).hexdigest()
    return ts_str, f"sha256={digest}"


METARANG_USER_AGENT = "MetaRang-Governance-Engine/2.3 (+https://github.com/WORLD-OF-METARANG/task-hub)"

CANONICAL_BRANCH_TITLES = {
    "ui-ux-design-systems": {
        "fa": "معماری رابط کاربری، تجربه کاربری و دیزاین سیستم",
        "en": "UI/UX Architecture & Spatial Design Systems",
    },
    "frontend-engineering": {
        "fa": "مهندسی فرانت‌اند مدرن، وب‌اپلیکیشن و رندرینگ وب",
        "en": "Modern Frontend Engineering & Web Rendering",
    },
    "frontend-web3-engineering": {
        "fa": "مهندسی فرانت‌اند و Web3 مرورگر",
        "en": "Frontend & Browser Web3",
    },
    "shared-client-runtime-sdk": {
        "fa": "کیت توسعه کلاینت، Web3 و لایه قرارداد مشترک (Shared SDK)",
        "en": "Shared Client Runtime SDK & Web3 Contracts",
    },
    "contract-bridge-specs": {
        "fa": "قراردادهای میان‌مخزنی، Protobuf و OpenAPI",
        "en": "Cross-Repo Contracts, Protobuf & OpenAPI Specs",
    },
    "algorithmic-specifications": {
        "fa": "الگوریتم‌های هسته، محاسبات توزیع‌شده و اقتصاد متارنگ",
        "en": "Core Algorithms & Mathematical Specifications",
    },
    "executive-architecture-rfcs": {
        "fa": "اسناد معماری کلان، منشور اجرایی و RFCهای سازمانی",
        "en": "Executive Architecture Charters & RFC Specifications",
    },
    "automated-media-intelligence": {
        "fa": "رسانه خودکار، دیسکاشن‌های دوزبانه و هوشمندی GEO/SEO",
        "en": "Automated Media Intelligence & GEO/SEO Publishing",
    },
    "governance-org-profile": {
        "fa": "پروفایل حاکمیتی سازمان و استانداردهای جهانی گیت‌هاب",
        "en": "Organization Governance Profile & Global Standards",
    },
    "backend-distributed": {
        "fa": "سیستم‌های توزیع‌شده، میکروسرویس و مهندسی بک‌اند",
        "en": "Distributed Systems, Microservices & Backend Engineering",
    },
    "3d-spatial-unity": {
        "fa": "موتور بازی‌سازی یونیتی ۶، دنیای سه‌بعدی و GIS",
        "en": "3D Spatial Worlds, Unity 6 & Geospatial Systems",
    },
    "blockchain-cryptography": {
        "fa": "بلاک‌چین، قراردادهای هوشمند، توکنومیکس و حاکمیت دائو",
        "en": "Blockchain, Smart Contracts, Tokenomics & DAO Governance",
    },
    "ai-agents-mcp": {
        "fa": "هوش مصنوعی، پروتکل MCP و عامل‌های نیمه‌هوشمند",
        "en": "Artificial Intelligence, MCP & Autonomous Agents",
    },
    "ai-codebase-intelligence": {
        "fa": "هوش مصنوعی و گراف دانش کدبیس",
        "en": "AI & Codebase Intelligence",
    },
    "devops-cybersecurity": {
        "fa": "امنیت سایبری، گیت خودکار CI/CD و زیرساخت ابری",
        "en": "Cybersecurity, Automated CI/CD Gates & Cloud Infrastructure",
    },
    "devsecops-automation": {
        "fa": "اتوماسیون DevSecOps، پایش زیرساخت و CI/CD",
        "en": "DevSecOps Automation & Infrastructure Audit",
    },
    "governance-task-ledger": {
        "fa": "حاکمیت تسک‌ها، دفترکل XP و رزومه بین‌المللی",
        "en": "Task Governance, XP Ledger & International Resumes",
    },
    "notification-routing": {
        "fa": "مسیریابی پیام‌رسان سازمانی و یکپارچه‌سازی اعلان‌ها",
        "en": "Enterprise Notification Routing & Bale Integration",
    },
    "systems-governance": {
        "fa": "معماری سیستم و حاکمیت دائو",
        "en": "Systems Architecture & DAO",
    },
    "architecture-topology": {
        "fa": "معماری کلان، توپولوژی و قراردادهای میان‌مخزنی",
        "en": "Enterprise Architecture, Topology & Shared Contracts",
    },
}


def post_signed_xp_award_callback(payload, webhook_url, hmac_secret, timeout=15):
    if not webhook_url or not hmac_secret:
        return {"ok": False, "skipped": True, "reason": "missing_url_or_secret"}
    raw_bytes = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ts_str, sig_header = sign_xp_award_payload(raw_bytes, hmac_secret)
    req = urllib.request.Request(
        webhook_url,
        data=raw_bytes,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": METARANG_USER_AGENT,
            "X-MetaRang-Signature-256": sig_header,
            "X-MetaRang-Timestamp": ts_str,
            "X-MetaRang-Delivery-Id": str(payload.get("delivery_id", "")),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body_text = resp.read().decode("utf-8", errors="replace")
            return {"ok": 200 <= resp.status < 300, "status": resp.status, "body": body_text}
    except urllib.error.HTTPError as err:
        return {"ok": False, "status": err.code, "error": err.read().decode("utf-8", errors="replace")}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def rank_medal(rank):
    if rank == 1:
        return "🥇 #1"
    if rank == 2:
        return "🥈 #2"
    if rank == 3:
        return "🥉 #3"
    return f"🎖️ #{rank}"


def render_contributor_profile_markdown(st, roster_map=None):
    """Generates full multi-ledger profile Markdown with GitHub-native green/red MathJax XP & Shields badges."""
    gh = st["github"]
    cid = st["citizen_id"]
    is_unclaimed = bool(st["is_unclaimed"])
    net_xp = round(float(st["total_xp"]), 1)
    live_xp = round(float(st["live_xp"]), 1)
    hist_xp = round(float(st["historical_xp"]), 1)
    sup_xp = round(float(st.get("supervisor_xp", 0.0)), 1)
    penalty_xp = round(float(st["penalty_xp"]), 1)
    author_pen_xp = round(float(st["author_penalty_xp"]), 1)
    pm_pen_xp = round(float(st["preview_miss_xp"]), 1)
    kpi_type, kpi_score = compute_contributor_kpi(st)
    tier_label, _, _ = resolve_tier_badge(net_xp)
    repos_set = sorted(st["repos_touched"])
    ht_count = len(st.get("historical_task_uids") or set()) or len(st["historical_deliveries"])
    unique_live_tasks = len(st.get("unique_live_task_uids") or {str(c.get("task_uid") or "").strip().upper() for c in st["completed"] if c.get("task_uid")})
    total_live_prs = len(st["completed"])
    sup_reviews = list(st.get("supervisor_reviews") or [])
    sup_awarded_cnt = sum(1 for r in sup_reviews if str(r.get("status") or "").upper() == "AWARDED_DEFECT_FREE")

    unclaimed_label = resolve_unclaimed_identity_label(gh, roster_map)
    header_id = f"@{gh} ({unclaimed_label})" if is_unclaimed else f"`{cid}` (@{gh})"
    net_badge = build_net_xp_badge(net_xp)
    status_badge = build_claim_status_badge(cid, gh, is_unclaimed=is_unclaimed, roster_map=roster_map)

    pl = [
        f"# رزومه بین‌المللی متن‌باز — {header_id}\n",
        f"{net_badge} {status_badge}\n",
        "**Verified International Open-Source Engineering Portfolio — `WORLD-OF-METARANG`**\n",
        f"- **ارگانیزیشن مرجع (Organization):** [`WORLD-OF-METARANG`](https://github.com/WORLD-OF-METARANG)",
        f"- **شناسه شهروندی (Citizen-ID):** `{unclaimed_label if is_unclaimed else cid}`",
        f"- **نشان سطح تخصصی (Engineering Tier):** {tier_label}",
        f"- **تراز خالص کل XP (Net XP Balance):** {format_xp_mathjax(net_xp)}",
        f"  - امتیاز زنده `task-hub` (Live Verified XP): {format_xp_mathjax(live_xp)}",
        f"  - امتیاز تاریخی تاییدشده (Historical-Verified Task XP): {format_xp_mathjax(hist_xp)}",
        f"  - امتیاز بازبینی، ضمانت کد و داوری نهایی سرپرست — ۲۰٪ (Supervisor/Arbiter Review XP): {format_xp_mathjax(sup_xp)}",
        f"  - جرائم پاسخگویی فعال (Active Accountability Penalties): {format_xp_mathjax(penalty_xp)} (Author: {format_xp_mathjax(author_pen_xp)} · Preview Miss 33%: {format_xp_mathjax(pm_pen_xp)})",
        f"- **شاخص کیفیت مهندسی ({kpi_type}):** `{kpi_type}: {kpi_score:.1f}/100`",
        f"- **دامنه مشارکت (Activity Footprint):** `✅ {unique_live_tasks} Tasks ({total_live_prs} PRs)` · `📜 {ht_count} HT-*` · `{sup_awarded_cnt}` بازبینی داوری سرپرست (+20%) · `{len(st['accountability_incidents'])}` خطای منتسب · `{len(st['preview_miss_records'])}` Preview Miss در `{len(repos_set)}` مخزن (`{', '.join(repos_set) or '-'}`)\n",
    ]

    if is_unclaimed:
        pl.extend([
            "> 🪪 **پروفایل Unclaimed (در انتظار اتصال شناسه شهروندی):** با مرج اولین Pull Request شامل `Citizen-ID: HM-XXXXXXX` در هر یک از مخازن `WORLD-OF-METARANG`، تمام تسک‌های تاریخی (`HT-*`)، امتیاز داوری سرپرست و کارنامه پاسخگویی این صفحه به‌صورت خودکار به رزومه رسمی `contributors/profiles/HM-XXXXXXX.md` منتقل شده و فایل `contributors/profiles/" + gh + ".md` حذف می‌گردد.\n",
        ])

    # Section 1: Live Verified Deliveries
    pl.append("## ۱. تسک‌های زنده و ارزیابی‌های تخصصی AI | Live Task-Hub Deliveries & AI Audits\n")
    if st["completed"]:
        eval_prefix = "../evaluations"
        pl.extend([
            "| شناسه تسک | مخزن | شاخه علمی | امتیاز پایه | ضریب KPI | امتیاز نهایی | سند ارزیابی AI | لینک PR |",
            "| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
        ])
        for c in st["completed"]:
            eval_link = f"[کارنامه AI]({eval_prefix}/{cid}/{c['task_uid']}.md)" if c.get("evaluation_path") else "-"
            pl.append(
                f"| `{c['task_uid']}` | `{c['target_repo']}` | `{c['science_branch']}` | {c['base_score']} | {c['q_exec']} | {format_xp_mathjax(c['final_score'])} | {eval_link} | [PR]({c['pr_url']}) |"
            )
        pl.append("")
    else:
        pl.append("> هنوز تسک زنده جدیدی پس از راه‌اندازی `task-hub` برای این حساب ثبت نشده است.\n")

    # Section 2: Historical-Verified Deliveries (with HT-*, multi-author share_pct%, pool XP, awarded XP)
    pl.append("## ۲. تحویل‌های تاریخی تاییدشده (`HT-*`) | Historical-Verified Tasks (100% PR / Multi-Author Split / 50% Direct Push)\n")
    if st["historical_deliveries"]:
        merged_pr_items = [d for d in st["historical_deliveries"] if d.get("delivery_mode") == "merged_pr"]
        dp_items = [d for d in st["historical_deliveries"] if d.get("delivery_mode") == "direct_push"]
        multi_items = [d for d in merged_pr_items if d.get("is_multi_author")]
        dp_raw_sum = sum(float(d.get("base_xp", 0.0)) for d in dp_items)
        dp_awd_sum = sum(float(d.get("awarded_xp", 0.0)) for d in dp_items)
        pr_awd_sum = sum(float(d.get("awarded_xp", 0.0)) for d in merged_pr_items)
        pl.append(
            f"- **جمع‌بندی تاریخی:** `{len(merged_pr_items)}` PR مرج‌شده (`{len(multi_items)}` چندنفره → {format_xp_mathjax(pr_awd_sum)}) + `{len(dp_items)}` گروه پوش مستقیم (`50%` از `{dp_raw_sum:,.1f} XP` پایه → {format_xp_mathjax(dp_awd_sum)})\n"
        )
        pl.extend([
            "| شناسه تسک تاریخی (`HT-*`) | مخزن | تاریخ | سطح | سهم (`share_pct%`) | استخر پایه و تفکیک امتیاز (EN / FA) | امتیاز نهایی | مرجع |",
            "| :--- | :--- | :---: | :---: | :---: | :--- | :---: | :---: |",
        ])
        for d in sorted(st["historical_deliveries"], key=lambda x: (x.get("merged_at") or "", x.get("historical_task_uid") or x.get("delivery_uid") or ""), reverse=True):
            mode = d.get("delivery_mode", "merged_pr")
            base_v = float(d.get("pool_base_xp", d.get("base_xp", 0.0)))
            awd_v = float(d.get("awarded_xp", 0.0))
            share_v = float(d.get("share_pct", 100.0))
            ht_id = d.get("historical_task_uid") or d.get("delivery_uid") or "-"
            if mode == "direct_push":
                detail_txt = f"50% of {base_v:,.0f} XP → +{awd_v:,.1f} XP (Direct Push) / ۵۰٪ از {base_v:,.0f} امتیاز پایه ← +{awd_v:,.1f} XP (پوش مستقیم)"
                if d.get("mass_format_capped"):
                    detail_txt += " · `L1 Format Cap`"
                ref_lbl = f"[Commit ({d.get('commit_count', len(d.get('commit_shas', [])))}c)]({d.get('pr_url', '')})"
            elif d.get("is_multi_author") or share_v < 99.99:
                detail_txt = f"{share_v:.2f}% share of {base_v:,.0f} XP pool → +{awd_v:,.1f} XP (Multi-Author PR) / سهم {share_v:.2f}٪ از استخر {base_v:,.0f} XP ← +{awd_v:,.1f} XP"
                ref_lbl = f"[PR #{d.get('pr_number')}]({d.get('pr_url', '')})"
            else:
                detail_txt = f"100% of {base_v:,.0f} XP → +{awd_v:,.1f} XP (Merged PR) / ۱۰۰٪ از {base_v:,.0f} امتیاز پایه ← +{awd_v:,.1f} XP (PR مرج‌شده)"
                if d.get("mass_format_capped"):
                    detail_txt += " · `L1 Format Cap`"
                ref_lbl = f"[PR #{d.get('pr_number')}]({d.get('pr_url', '')})"
            dt = str(d.get("merged_at") or "")[:10]
            pl.append(
                f"| `{ht_id}` | `{d.get('target_repo')}` | {dt} | `{d.get('tier')}` | `{share_v:.2f}%` | {detail_txt} | {format_xp_mathjax(awd_v)} | {ref_lbl} |"
            )
        pl.append("")
    else:
        pl.append("> رکورد تاریخی مجزایی ثبت نشده است.\n")

    # Section 3: Supervisor & Final Human Code Arbiter Credit (+20%)
    pl.append("## ۳. امتیاز بازبینی، ضمانت کد و داوری نهایی سرپرست — ۲۰٪ | Supervisor & Final Human Code Arbiter Credit (+20%)\n")
    if sup_reviews:
        denied_cnt = sum(1 for r in sup_reviews if str(r.get("status") or "").upper() != "AWARDED_DEFECT_FREE")
        pl.append(
            f"- **جمع‌بندی داوری سرپرست:** `{sup_awarded_cnt}` PR بدون خطا تأیید/ادغام‌شده ({format_xp_mathjax(sup_xp)}) · `{denied_cnt}` PR دارای خطای ثبت‌شده در `accountability-log.json` (`0.0 XP` پاداش)\n"
        )
        pl.extend([
            "| شناسه داوری | تسک تاریخی | مخزن | نقش سرپرست | نویسندگان PR | امتیاز پایه PR | سهم پاداش | وضعیت ممیزی | امتیاز داوری | مرجع |",
            "| :--- | :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |",
        ])
        for sr in sorted(sup_reviews, key=lambda x: (x.get("merged_at") or "", x.get("review_uid") or ""), reverse=True):
            status_u = str(sr.get("status") or "").upper()
            authors_txt = ", ".join(f"`@{a}`" for a in (sr.get("pr_authors") or [])) or "-"
            if status_u == "AWARDED_DEFECT_FREE":
                st_lbl = "✅ Defect-Free (+20%)"
            else:
                incs = ", ".join(sr.get("linked_incident_ids") or [])
                st_lbl = f"🚫 Denied Faulty PR ({incs or 'Accountability'})"
            pl.append(
                f"| `{sr.get('review_uid')}` | `{sr.get('historical_task_uid', '-')}` | `{sr.get('target_repo')}` | `{sr.get('role')}` | {authors_txt} | `{float(sr.get('pr_base_xp', 0.0)):,.0f}` | `{float(sr.get('bonus_pct', 0.0)):.2f}%` | {st_lbl} | {format_xp_mathjax(sr.get('awarded_xp', 0.0))} | [PR #{sr.get('pr_number')}]({sr.get('pr_url', '')}) |"
            )
        pl.append("")
    else:
        pl.append("> تاکنون بازبینی/داوری نهایی سرپرستی (`+20%`) برای PRهای سایر توسعه‌دهندگان روی `main` برای این حساب ثبت نشده است.\n")

    # Section 4: Engineering Accountability & Preview Miss Log
    pl.append("## ۴. کارنامه پاسخگویی مهندسی و مسئولیت بازبینی (`GOV-PROTO-2026-001`) | Engineering Accountability & Preview Miss\n")
    if st["accountability_incidents"] or st["preview_miss_records"]:
        owned_incident_ids = [
            str(r.get("incident_id")).strip()
            for r in (st["accountability_incidents"] + st["preview_miss_records"])
            if r.get("incident_id")
        ]
        profile_appeals = list(st.get("accountability_appeals") or [])
        contested_inc_set = set()
        for apl in profile_appeals:
            for inc_id in apl.get("incident_ids") or ([apl.get("incident_id")] if apl.get("incident_id") else []):
                if inc_id:
                    contested_inc_set.add(str(inc_id).strip().upper())

        pl.extend([
            "| شناسه حادثه | یافته | مخزن | نقش | شدت | ضریب تکرار | وضعیت خوداصلاحی / اعتراض | کسر امتیاز | موقعیت کد |",
            "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |",
        ])
        for inc in st["accountability_incidents"]:
            repo_s = re.sub(r"^WORLD-OF-METARANG/", "", str(inc.get("pilot_repo") or inc.get("repository") or ""), flags=re.IGNORECASE)
            inc_id_u = str(inc.get("incident_id") or "").strip().upper()
            remed_status = str(inc.get("remediation_status") or "").strip().upper()
            if remed_status == "SELF_REMEDIATED" or inc.get("self_remediated"):
                remed = "🛡️ Self-Remediated (75% Forgiven)"
            elif remed_status == "REMEDIATED_BY_PEER":
                peer_by = inc.get("remediated_by") or "peer"
                remed = f"🤝 Remediated by Peer ({peer_by})"
            else:
                remed = "⏳ Open (75% forgiveness eligible)"
            if inc_id_u in contested_inc_set or inc.get("appeal_status") == "APPEAL_FILED_PENDING_AI_ARBITRATION":
                remed = f"{remed} · {APPEAL_PENDING_STATUS_FA}"
            mult = inc.get("repeat_escalation_multiplier", 1.0)
            occ = inc.get("occurrence_in_category", 1)
            loc = inc.get("location") or inc.get("category") or "-"
            pl.append(
                f"| `{inc.get('incident_id')}` | `{inc.get('finding_id', inc.get('task_uid', '-'))}` | `{repo_s}` | Author | **{inc.get('severity')}** | `{mult}x` (Occ #{occ}) | {remed} | {format_xp_mathjax(inc.get('active_xp_penalty', 0.0))} | `{loc}` |"
            )
        for pm in st["preview_miss_records"]:
            repo_s = re.sub(r"^WORLD-OF-METARANG/", "", str(pm.get("pilot_repo") or pm.get("repository") or ""), flags=re.IGNORECASE)
            inc_id_u = str(pm.get("incident_id") or "").strip().upper()
            loc = pm.get("location") or pm.get("category") or "-"
            pr_n = (pm.get("preview_miss_reviewer") or {}).get("pr_number")
            pm_status = "Shared Merger/Reviewer Liability"
            if inc_id_u in contested_inc_set or pm.get("appeal_status") == "APPEAL_FILED_PENDING_AI_ARBITRATION":
                pm_status = f"{pm_status} · {APPEAL_PENDING_STATUS_FA}"
            pl.append(
                f"| `{pm.get('incident_id')}` | `{pm.get('finding_id', pm.get('task_uid', '-'))}` | `{repo_s}` | Preview Miss (33% · PR #{pr_n}) | **{pm.get('severity')}** | `0.33x` | {pm_status} | {format_xp_mathjax(pm.get('preview_miss_xp', 0.0))} | `{loc}` |"
            )
        pl.append("")

        appeal_url = build_appeal_defense_url(gh, cid, owned_incident_ids, is_unclaimed=is_unclaimed)
        pl.extend([
            "### 🛡️ جایگاه ثبت دفاعیه، اعتراض رسمی و مستندات متخصص (Specialist Defense & Evidence Record)",
            "",
            f"- **ورود مستقیم به فرم ثبت دفاعیه و مستندات:** [⚖️ ثبت دفاعیه و مستندات برای این کارنامه (مخصوص حساب @{gh})]({appeal_url})",
            f"- **قانون احراز هویت قطعی مالکیت (`GOV-PROTO-2026-001`):** ثبت دفاعیه، پیوست شواهد و اعتراض به کسورات این کارنامه **صرفاً** با حساب گیت‌هاب رسمی صاحب کارنامه (`@{gh}`) مجاز است. ارسال از هر حساب دیگر به‌صورت خودکار رد و بسته می‌شود (`appeal:unauthorized-actor`).",
            "",
        ])

        if profile_appeals:
            for apl in profile_appeals:
                aid = apl.get("appeal_id") or "APL-UNKNOWN"
                inc_list = apl.get("incident_ids") or ([apl.get("incident_id")] if apl.get("incident_id") else [])
                inc_badges = ", ".join(f"`{x}`" for x in inc_list) if inc_list else "-"
                submitted_at = apl.get("submitted_at_utc") or "-"
                remedy = apl.get("requested_remedy") or "ANNUL_PENALTY"
                contested_xp = float(apl.get("contested_xp", 0.0))
                issue_ref = f" · [مشاهده پرونده اعتراض]({apl['issue_url']})" if apl.get("issue_url") else ""
                stmt = str(apl.get("defense_statement") or "").strip()
                quoted_stmt = "\n".join(f"> {line}" if line.strip() else ">" for line in stmt.splitlines())
                ev_links = apl.get("evidence_links") or []
                verdict = apl.get("smart_arbitration_verdict") or {}
                ruling = verdict.get("final_ruling") or "Pending Smart Arbitration Council & Had-e-Tasar Quorum"

                pl.extend([
                    f"#### 📄 دفاعیه ثبت‌شده `{aid}` — {APPEAL_PENDING_STATUS_FA}",
                    f"- **حوادث مورد اعتراض (Contested Incidents):** {inc_badges} · **مجموع امتیاز مورد اعتراض:** {format_xp_mathjax(contested_xp)}",
                    f"- **درخواست اصلاحی (Requested Remedy):** `{remedy}` · **زمان ثبت (UTC):** `{submitted_at}` · **ثبت‌کننده احرازشده:** `@{gh}` (GitHub ID: `{apl.get('submitted_by_github_id', '-')}`){issue_ref}",
                    f"- **وضعیت داوری هوشمند (Smart Arbitration Verdict):** `{ruling}`",
                    "",
                    quoted_stmt,
                    "",
                ])
                if ev_links:
                    pl.append("- **مستندات و شواهد پیوست (Supporting Evidence):**")
                    for ev in ev_links:
                        ev_s = str(ev).strip()
                        if ev_s.startswith(("http://", "https://")):
                            pl.append(f"  - [{ev_s}]({ev_s})")
                        else:
                            pl.append(f"  - `{ev_s}`")
                    pl.append("")
        else:
            pl.append(
                f"> ℹ️ تاکنون دفاعیه یا اعتراض مستندی برای کسورات این کارنامه ثبت نشده است. صاحب حساب `@{gh}` می‌تواند از طریق لینک مستقیم بالا دفاعیه و شواهد خود را ثبت کند تا مستقیماً در همین گزارش نمایش داده شود.\n"
            )
    else:
        pl.append("> ✅ بدون حادثه امنیتی یا Preview Miss ثبت‌شده در کارنامه پاسخگویی.\n")

    return "\n".join(pl) + "\n"


README_I18N_LABELS = {
    "en": {
        "heading": "### 🏆 Unified All-Contributor Hall of Fame & Net XP Leaderboard | تالار افتخارات و رتبه‌بندی جامع مشارکت‌کنندگان",
        "subtitle": "Transparent multi-ledger ranking across all 41 `WORLD-OF-METARANG` repositories: `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (strictly no zero floor).",
        "cols": ("Rank", "Developer", "Profile ID / Status", "Career Tier", "Live XP", "Historical XP", "Supervisor (+20%)", "Penalties", "Net Total XP", "HT-* Tasks", "Portfolio"),
        "resume_lbl": "📘 Resume",
        "ai_lbl": "🤖 AI Audits",
        "footer": "📌 **Formula:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · Full ledger: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json) · [**`ledger/historical-tasks-catalog.json`**]({rel}/ledger/historical-tasks-catalog.json)",
    },
    "fa": {
        "heading": "### 🏆 تالار افتخارات، کاتالوگ تسک‌های تاریخی (`HT-*`) و رتبه‌بندی جامع تمامی مشارکت‌کنندگان ۴۱ مخزن",
        "subtitle": "در زیست‌بوم متن‌باز **`WORLD-OF-METARANG`**، تراز خالص کل هر مشارکت‌کننده برابر است با `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (بدون کف صفر).",
        "cols": ("رتبه", "توسعه‌دهنده", "وضعیت شناسه", "سطح تخصصی", "زنده (Live)", "تاریخی (Hist)", "داوری سرپرست (۲۰٪)", "جرائم پاسخگویی", "تراز خالص (Net XP)", "تسک‌های HT-*", "رزومه بین‌الملل"),
        "resume_lbl": "📘 رزومه",
        "ai_lbl": "🤖 کارنامه AI",
        "footer": "📌 **فرمول شفاف:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · جدول کامل: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json) · [**`ledger/historical-tasks-catalog.json`**]({rel}/ledger/historical-tasks-catalog.json)",
    },
    "ar": {
        "heading": "### 🏆 لوحة الشرف الموحدة وتصنيف جميع المساهمين عبر ٤١ مستودعًا (Net XP)",
        "subtitle": "تصنيف شفاف متعدد الدفاتر عبر جميع مستودعات `WORLD-OF-METARANG`: `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (بدون حد أدنى صفري).",
        "cols": ("الترتيب", "المطور", "حالة الهوية", "المستوى المهني", "Live XP", "التاريخي", "مراجعة المشرف (+20%)", "الخصومات", "صافي Net XP", "مهام HT-*", "السيرة الذاتية"),
        "resume_lbl": "📘 السيرة",
        "ai_lbl": "🤖 تقييمات AI",
        "footer": "📌 **المعادلة:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · السجل الكامل: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
    "ru": {
        "heading": "### 🏆 Единый рейтинг всех контрибьюторов и каталог исторических задач (41 репозиторий)",
        "subtitle": "Прозрачный мультилиджер-рейтинг `WORLD-OF-METARANG`: `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (без нулевого порога).",
        "cols": ("Ранг", "Разработчик", "Статус ID", "Уровень", "Live XP", "Исторический XP", "Ревью (+20%)", "Штрафы", "Итого Net XP", "Задачи HT-*", "Портфолио"),
        "resume_lbl": "📘 Резюме",
        "ai_lbl": "🤖 AI-отчёты",
        "footer": "📌 **Формула:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · Полный реестр: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
    "zh": {
        "heading": "### 🏆 41 仓库全员贡献者统一排行榜与历史任务目录（Net XP）",
        "subtitle": "`WORLD-OF-METARANG` 透明多账本排名：`Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties`（无零底限）。",
        "cols": ("排名", "开发者", "身份状态", "专业等级", "实时 XP", "历史 XP", "主管评审 (+20%)", "问责扣分", "净总 XP", "HT-* 任务数", "国际履历"),
        "resume_lbl": "📘 履历",
        "ai_lbl": "🤖 AI 评审",
        "footer": "📌 **公式：** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · 完整榜单：[**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
    "tr": {
        "heading": "### 🏆 Birleşik Tüm Katılımcılar Liderlik Tablosu ve 41 Depo Tarihsel Görev Kataloğu (Net XP)",
        "subtitle": "Tüm 41 `WORLD-OF-METARANG` deposunda şeffaf çoklu defter sıralaması: `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (sıfır taban yok).",
        "cols": ("Sıra", "Geliştirici", "Kimlik Durumu", "Kariyer Seviyesi", "Canlı XP", "Tarihsel XP", "Yönetici (+20%)", "Cezalar", "Net Toplam XP", "HT-* Görev", "Portföy"),
        "resume_lbl": "📘 Özgeçmiş",
        "ai_lbl": "🤖 AI Denetimleri",
        "footer": "📌 **Formül:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · Tam liste: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
    "ja": {
        "heading": "### 🏆 全41リポジトリ統合コントリビューター・リーダーボード & 履歴タスクカタログ（Net XP）",
        "subtitle": "`WORLD-OF-METARANG` 全41リポジトリの透明なマルチ台帳ランキング：`Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties`（ゼロ下限なし）。",
        "cols": ("順位", "開発者", "ID ステータス", "キャリア階層", "ライブ XP", "履歴 XP", "レビュアー (+20%)", "ペナルティ", "純合計 Net XP", "HT-* タスク", "ポートフォリオ"),
        "resume_lbl": "📘 履歴書",
        "ai_lbl": "🤖 AI監査",
        "footer": "📌 **計算式:** `Net XP = Live Task-Hub XP + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` · 全記録: [**`contributors/LEADERBOARD.md`**]({rel}/contributors/LEADERBOARD.md) · [**`ledger/contributors-xp.json`**]({rel}/ledger/contributors-xp.json)",
    },
}


def build_readme_developer_component(ranked, branch_titles, lang="en", rel_prefix=".", roster_map=None):
    cfg = README_I18N_LABELS.get(lang, README_I18N_LABELS["en"])
    rel = rel_prefix.rstrip("/")
    prof_prefix = f"{rel}/contributors/profiles"
    eval_prefix = f"{rel}/contributors/evaluations"

    lines = [
        README_START_MARKER,
        '<div align="center">',
        "",
        cfg["heading"],
        "",
        cfg["subtitle"],
        "",
        "</div>",
        "",
    ]

    if ranked:
        lines.append('<table align="center">')
        lines.append("  <tr>")
        for idx, st in enumerate(ranked[:6], start=1):
            kpi_type, kpi_score = compute_contributor_kpi(st)
            tier_label, tier_slug, tier_hex = resolve_tier_badge(st["total_xp"])
            top_br_id = max(st["branches"].items(), key=lambda kv: kv[1])[0] if st["branches"] else "backend-distributed"
            top_br_info = branch_titles.get(top_br_id, {"fa": top_br_id, "en": top_br_id})
            repos_count = len(st.get("repos_touched") or {c.get("target_repo", "") for c in st["completed"] if c.get("target_repo")})
            gh_user = st["github"]
            cid = st["citizen_id"]
            is_unclaimed = bool(st.get("is_unclaimed"))
            profile_rel = build_profile_rel_path(cid, gh_user, is_unclaimed=is_unclaimed, prefix=prof_prefix)
            medal = rank_medal(idx)
            id_badge = (
                f"<sub>{resolve_unclaimed_identity_label(gh_user, roster_map)}</sub>"
                if is_unclaimed
                else f"🆔 <code>{cid}</code>"
            )
            eval_suffix = "" if is_unclaimed else f' · <a href="{eval_prefix}/{cid}/">{cfg["ai_lbl"]}</a>'
            unique_live_tasks = len(st.get("unique_live_task_uids") or {str(c.get("task_uid") or "").strip().upper() for c in st["completed"] if c.get("task_uid")})
            total_live_prs = len(st["completed"])
            ht_cnt = len(st.get("historical_task_uids") or set()) or len(st.get("historical_deliveries", []))
            sup_xp = round(float(st.get("supervisor_xp", 0.0)), 1)
            avatar_url = f"https://github.com/{gh_user}.png?size=120" if not gh_user.startswith("git-") else "https://github.com/ghost.png?size=120"
            gh_href = f"https://github.com/{gh_user}" if not gh_user.startswith("git-") else f"{profile_rel}"

            lines.extend([
                '    <td align="center" width="290">',
                f'      <a href="{gh_href}">',
                f'        <img src="{avatar_url}" width="96" height="96" alt="@{gh_user}" style="border-radius:50%;" />',
                "      </a><br/>",
                f"      <strong>{medal} — @{gh_user}</strong><br/>",
                f"      {id_badge}<br/>",
                f'      <img src="https://img.shields.io/badge/Tier-{tier_slug}-{tier_hex}?style=flat-square" alt="{tier_label}" /><br/>',
                f"      <sub><strong>{st['total_xp']:,.1f} Net XP</strong> · Sup+20%: <strong>+{sup_xp:,.1f}</strong> · {kpi_type}: <strong>{kpi_score:.1f}/100</strong></sub><br/>",
                f"      <sub>✅ {unique_live_tasks} Tasks ({total_live_prs} PRs) · 📜 {ht_cnt} HT-* ({repos_count} repos)</sub><br/>",
                f"      <sub>🔬 {top_br_info['en']}</sub><br/>",
                f'      <a href="{profile_rel}">{cfg["resume_lbl"]}</a>{eval_suffix}',
                "    </td>",
            ])
            if idx % 3 == 0 and idx < min(6, len(ranked)):
                lines.append("  </tr>\n  <tr>")
        lines.append("  </tr>")
        lines.append("</table>\n")

        c = cfg["cols"]
        lines.extend([
            f"| {c[0]} | {c[1]} | {c[2]} | {c[3]} | {c[4]} | {c[5]} | {c[6]} | {c[7]} | {c[8]} | {c[9]} | {c[10]} |",
            "| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
        ])

        for idx, st in enumerate(ranked, start=1):
            tier_label, _, _ = resolve_tier_badge(st["total_xp"])
            gh_user = st["github"]
            cid = st["citizen_id"]
            is_unclaimed = bool(st.get("is_unclaimed"))
            profile_rel = build_profile_rel_path(cid, gh_user, is_unclaimed=is_unclaimed, prefix=prof_prefix)
            ht_cnt = len(st.get("historical_task_uids") or set()) or len(st.get("historical_deliveries", []))
            if gh_user.startswith("git-"):
                avatar_inline = f'`{gh_user}`'
            else:
                avatar_inline = f'<img src="https://github.com/{gh_user}.png?size=40" width="24" height="24" align="absmiddle" /> [**@{gh_user}**](https://github.com/{gh_user})'
            status_cell = resolve_unclaimed_identity_label(gh_user, roster_map) if is_unclaimed else f"`Claimed {cid}`"
            portfolio_links = (
                f"[{cfg['resume_lbl']}]({profile_rel})"
                if is_unclaimed
                else f"[{cfg['resume_lbl']}]({profile_rel}) · [{cfg['ai_lbl']}]({eval_prefix}/{cid}/)"
            )
            lines.append(
                f"| **{rank_medal(idx)}** | {avatar_inline} | {status_cell} | {tier_label} | {format_xp_mathjax(st.get('live_xp', 0.0))} | {format_xp_mathjax(st.get('historical_xp', 0.0))} | {format_xp_mathjax(st.get('supervisor_xp', 0.0))} | {format_xp_mathjax(st.get('penalty_xp', 0.0))} | {format_xp_mathjax(st['total_xp'])} | `{ht_cnt}` | {portfolio_links} |"
            )
    else:
        lines.append("> ⏳ Awaiting first verified contributor.\n")

    lines.extend([
        "",
        "> " + cfg["footer"].format(rel=rel),
        README_END_MARKER,
    ])
    return "\n".join(lines)


DOC_REV_LINE_RE = re.compile(r"<!--\s*METARANG-DOC-REV:\s*[^\n]+-->")
STANDALONE_RANKING_RE = re.compile(
    r"(?m)^" + re.escape(README_START_MARKER) + r"\r?\n[\s\S]*?^" + re.escape(README_END_MARKER) + r"$"
)
CORRUPTED_TABLE_CELL_RE = re.compile(
    r"\| `dynamic_readme_markers` \| `\[" + '"' + re.escape(README_START_MARKER) + r"[\s\S]*?" + re.escape(README_END_MARKER) + r'"\]` \|'
)


def sync_developer_ranking_into_readme(path, component_md, doc_rev_iso=None, doc_rev_tag="MR-DEEP-HISTORICAL-TASKS-AND-PROFILES-41REPOS"):
    if not os.path.exists(path):
        return False
    orig_txt = open(path, "r", encoding="utf-8").read()
    txt = orig_txt

    # Self-heal any prior table-cell corruption on `dynamic_readme_markers`
    clean_cell = '| `dynamic_readme_markers` | `["<!-- METARANG-DEVELOPER-RANKING:START -->", "<!-- METARANG-DEVELOPER-RANKING:END -->"]` |'
    if CORRUPTED_TABLE_CELL_RE.search(txt):
        txt = CORRUPTED_TABLE_CELL_RE.sub(lambda _: clean_cell, txt)

    if STANDALONE_RANKING_RE.search(txt):
        txt = STANDALONE_RANKING_RE.sub(lambda _: component_md, txt, count=1)
    else:
        anchor = "| `bale_rpc_binding` | `BALE_ROUTER -> metarang-github-bale-router (BaleRouterRPC)` |"
        if anchor in txt:
            txt = txt.replace(anchor, anchor + "\n\n" + component_md, 1)
        else:
            txt = txt.rstrip() + "\n\n" + component_md + "\n"

    if doc_rev_iso:
        stamp = f"<!-- METARANG-DOC-REV: {doc_rev_iso} | {doc_rev_tag} -->"
        if DOC_REV_LINE_RE.search(txt):
            txt = DOC_REV_LINE_RE.sub(lambda _: stamp, txt, count=1)
        else:
            # Place cleanly right after METARANG-7LANG-HEADER-END if present, else at top
            hdr_end = "<!-- METARANG-7LANG-HEADER-END -->"
            if hdr_end in txt:
                txt = txt.replace(hdr_end, hdr_end + "\n" + stamp, 1)
            else:
                txt = stamp + "\n" + txt

    if txt != orig_txt:
        write_md(path, txt)
        return True
    return False


def resolve_appeal_status_summary(st):
    appeals = list(st.get("accountability_appeals") or [])
    if appeals:
        return f"APPEAL_FILED ({len(appeals)})"
    has_pen = bool(st.get("accountability_incidents") or st.get("preview_miss_records"))
    if has_pen:
        return "NO_APPEAL_FILED (PENALTIES_ACTIVE)"
    return "CLEAN_RECORD"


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


def build_contributors_master_sheet_doc(ranked, updated_at_iso, roster_map=None):
    if roster_map is None:
        roster_map = load_citizen_roster_map("schema/citizen-roster.json")
    rows = []
    for idx, st in enumerate(ranked, start=1):
        gh = st["github"]
        cid = st["citizen_id"]
        is_unclaimed = bool(st["is_unclaimed"])
        tier_label, _, _ = resolve_tier_badge(st["total_xp"])
        ht_count = len(st.get("historical_task_uids") or set()) or len(st.get("historical_deliveries", []))
        unique_live_tasks = len(
            st.get("unique_live_task_uids")
            or {str(c.get("task_uid") or "").strip().upper() for c in st.get("completed") or [] if c.get("task_uid")}
        )
        live_prs_count = len(st.get("completed") or [])
        kpi_type, kpi_score = compute_contributor_kpi(st)
        status_txt = (
            resolve_unclaimed_identity_label(gh, roster_map).replace("🆔 ", "")
            if is_unclaimed
            else f"CLAIMED ({cid})"
        )
        rows.append({
            "rank": idx,
            "profile_id_or_login": gh if is_unclaimed else cid,
            "citizen_id_status": status_txt,
            "github_login": gh,
            "career_tier": tier_label,
            "repos_contributed_count": len(st.get("repos_touched") or set()),
            "live_tasks_count": unique_live_tasks,
            "live_prs_count": live_prs_count,
            "historical_tasks_count": ht_count,
            "kpi_type": kpi_type,
            "kpi_score_100": kpi_score,
            "live_xp": round(float(st.get("live_xp", 0.0)), 1),
            "historical_verified_xp": round(float(st.get("historical_xp", 0.0)), 1),
            "supervisor_arbiter_xp": round(float(st.get("supervisor_xp", 0.0)), 1),
            "active_penalties_xp": round(float(st.get("penalty_xp", 0.0)), 1),
            "appeal_status": resolve_appeal_status_summary(st),
            "net_total_xp": round(float(st.get("total_xp", 0.0)), 1),
            "profile_github_url": build_profile_url(cid, gh, is_unclaimed=is_unclaimed),
            "updated_at_utc": updated_at_iso,
        })
    return {
        "schema_version": "1.1.0",
        "sheet_tab_name": "Contributors_Master",
        "task_uid": "MR-PATH1-STEP4B-GOVERNANCE-STABILIZATION-AND-XP-RECALIBRATION",
        "updated_at_utc": updated_at_iso,
        "columns": list(CONTRIBUTORS_MASTER_SHEET_COLUMNS),
        "total_rows": len(rows),
        "rows": rows,
    }


def main():
    from datetime import datetime, timezone

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    registry = load_json("schema/repo-registry.json")
    taxonomy = load_json("schema/taxonomy-sciences.json")
    tasks_data = load_json("ledger/tasks-index.json")
    applicants = load_json("ledger/applicants-log.json")
    completions = load_json("ledger/verified-completions.json")

    historical_path = "ledger/historical-deliveries.json"
    historical_doc = load_json(historical_path) if os.path.exists(historical_path) else {"deliveries": []}
    supervisor_path = "ledger/supervisor-reviews.json"
    supervisor_doc = load_json(supervisor_path) if os.path.exists(supervisor_path) else {"reviews": []}
    catalog_path = "ledger/historical-tasks-catalog.json"
    catalog_doc = load_json(catalog_path) if os.path.exists(catalog_path) else None
    accountability_path = "ledger/accountability-log.json"
    accountability_doc = load_json(accountability_path) if os.path.exists(accountability_path) else {"records": []}
    appeals_path = "ledger/accountability-appeals.json"
    appeals_doc = load_json(appeals_path) if os.path.exists(appeals_path) else {"appeals": {}}
    dispatch_state_path = "ledger/forensic-bug-dispatch-state.json"
    dispatch_state_doc = load_json(dispatch_state_path) if os.path.exists(dispatch_state_path) else None

    roster_map = load_citizen_roster_map("schema/citizen-roster.json")

    # Option A (MR-PATH1-STEP4B): Retroactively & deterministically cap MULTI_REPO Task-UID XP
    recal_res = recalibrate_multi_repo_completions(completions, tasks_data)
    if recal_res["changed"]:
        completions["updated_at"] = now_iso
        write_json("ledger/verified-completions.json", completions)

    # Auto-claim hook: bind any unclaimed records whose GitHub login now has a verified HM-ID
    claim_res = auto_claim_unclaimed_contributors(
        completions,
        historical_doc,
        accountability_doc,
        profiles_dir="contributors/profiles",
        supervisor_doc=supervisor_doc,
        catalog_doc=catalog_doc,
    )

    # Automated 75% Self-Remediated forgiveness & peer-remediation reconciliation
    remed_res = reconcile_accountability_remediations(
        completions,
        accountability_doc,
        dispatch_state_doc=dispatch_state_doc,
    )
    if remed_res["changed"]:
        accountability_doc["updated_at"] = now_iso

    if claim_res["hist_changed"] and os.path.exists(historical_path):
        write_json(historical_path, historical_doc)
    if (claim_res["acc_changed"] or remed_res["changed"]) and os.path.exists(accountability_path):
        write_json(accountability_path, accountability_doc)
    if claim_res["sup_changed"] and os.path.exists(supervisor_path):
        write_json(supervisor_path, supervisor_doc)
    if claim_res["cat_changed"] and catalog_doc is not None and os.path.exists(catalog_path):
        write_json(catalog_path, catalog_doc)

    total_repos = registry.get("total_repositories") or len(registry.get("repositories", []))

    branch_titles = dict(CANONICAL_BRANCH_TITLES)
    for br in taxonomy.get("branches", []):
        branch_titles[br["id"]] = {"fa": br["title_fa"], "en": br["title_en"]}

    repos_by_branch = defaultdict(list)
    for r in registry.get("repositories", []):
        r_br = str(r.get("science_branch") or "").strip()
        if r_br:
            repos_by_branch[r_br].append(r)

    tasks_by_branch = defaultdict(list)
    for t in tasks_data.get("tasks", []):
        tasks_by_branch[t.get("science_branch", "backend-distributed")].append(t)

    dual = compute_dual_ledger_stats(
        completions,
        historical_doc=historical_doc,
        accountability_doc=accountability_doc,
        registry=registry,
        appeals_doc=appeals_doc,
        supervisor_doc=supervisor_doc,
    )
    contrib_stats = dual["contrib_stats"]
    ranked = dual["ranked"]
    branch_top = dual["branch_top"]

    # Emit unified all-contributor JSON ledgers (contributors-xp.json + Contributors_Master sheet payload)
    contributors_xp_doc = build_contributors_xp_doc(ranked, now_iso, roster_map=roster_map)
    write_json("ledger/contributors-xp.json", contributors_xp_doc)
    contributors_sheet_doc = build_contributors_master_sheet_doc(ranked, now_iso, roster_map=roster_map)
    write_json("ledger/contributors-master-sheet.json", contributors_sheet_doc)

    sci_index = [
        "# 🏛️ نقشه طبقه‌بندی علوم، مخازن استاندارد و متخصصان WORLD-OF-METARANG\n",
        f"تمامی **{total_repos} مخزن عمومی** ارگانیزیشن [`WORLD-OF-METARANG`](https://github.com/WORLD-OF-METARANG) و امتیازات معتبر مجریان در ۷ شاخه علمی زیر دسته‌بندی می‌شوند.\n",
        "| شاخه علمی | تعداد مخازن | تسک‌های صف | فایل مرجع |",
        "| :--- | :---: | :---: | :--- |"
    ]

    for br in taxonomy["branches"]:
        bid = br["id"]
        brepos = repos_by_branch.get(bid, [])
        btasks = tasks_by_branch.get(bid, [])
        fname = os.path.basename(br["file"])
        sci_index.append(f"| **{br['title_fa']}** (`{br['title_en']}`) | {len(brepos)} | {len(btasks)} | [{fname}](./{fname}) |")

        lines = [
            f"# {br['title_fa']}",
            f"**{br['title_en']}**\n",
            f"**پشته فناوری مرجع:** `{'` · `'.join(br['core_stack'])}`\n",
            "## مخازن رسمی این شاخه در WORLD-OF-METARANG\n",
            "| مخزن | نام سابق (`iranpsc`) | پشته فناوری واقعی | موج | لایسنس هدف | تیم‌های مالک |",
            "| :--- | :--- | :--- | :---: | :---: | :--- |"
        ]
        for r in brepos:
            stack_txt = ", ".join(r.get("detected_stack", [])[:5]) if r.get("detected_stack") else r.get("raw_tech_summary", "-")
            teams_txt = ", ".join(f"`{t}`" for t in r.get("owning_teams", []))
            lines.append(f"| [{r['name']}]({r['url']}) | `{r.get('legacy_name', '-')}` | {stack_txt} | {r.get('wave', 1)} | `{r.get('target_license', 'AGPL-3.0')}` | {teams_txt} |")

        lines.append("\n## تسک‌های ثبت‌شده در صف این شاخه\n")
        if btasks:
            lines.append("| شناسه تسک | اپیک | مخزن مقصد | سطح | امتیاز پایه | نسخه تمپلیت | وضعیت |")
            lines.append("| :--- | :---: | :--- | :---: | :---: | :---: | :---: |")
            for t in btasks:
                st_val = t.get("status") or t.get("stage", "scheduled")
                lines.append(f"| `{t['task_uid']}` | `{t.get('epic_uid', '-')}` | `{t['target_repo']}` | `{t['tier']}` | **{t['base_score']}** | `{t.get('template_version', 'v2.2.0')}` | `{st_val}` |")
        else:
            lines.append("> هنوز تسکی در صف این شاخه ثبت نشده است.\n")

        lines.append("\n## برترین مجریان تأییدشده این شاخه\n")
        leaders = sorted(branch_top[bid].items(), key=lambda x: x[1], reverse=True)
        if leaders:
            lines.append("| رتبه | شناسه شهروندی | گیت‌هاب | تراز خالص شاخه | رزومه |")
            lines.append("| :---: | :--- | :--- | :---: | :--- |")
            for rank, (pkey, xp) in enumerate(leaders, start=1):
                st = contrib_stats[pkey]
                gh = st["github"]
                cid_disp = (
                    resolve_unclaimed_identity_label(gh, roster_map)
                    if st["is_unclaimed"]
                    else f"`{st['citizen_id']}`"
                )
                prof_rel = build_profile_rel_path(st["citizen_id"], gh, is_unclaimed=st["is_unclaimed"], prefix="../contributors/profiles")
                lines.append(f"| {rank} | {cid_disp} | @{gh} | {format_xp_mathjax(xp)} | [مشاهده رزومه]({prof_rel}) |")
        else:
            lines.append("> پس از مرج اولین Pull Request تأییدشده توسط Gemini Spec Gate، امتیاز مجریان به‌صورت خودکار اینجا ثبت می‌شود.\n")

        write_md(br["file"], "\n".join(lines) + "\n")

    write_md("sciences/README.md", "\n".join(sci_index) + "\n")

    lb = [
        f"# 🏆 جدول رتبه‌بندی جامع {total_repos} مخزن، داوری سرپرست و کارنامه پاسخگویی WORLD-OF-METARANG | Verified Master Leaderboard\n",
        "تراز خالص هر مشارکت‌کننده برابر است با `Net XP = Live Task-Hub XP (Option A Multi-Repo Cap) + Historical-Verified Task XP + Supervisor/Arbiter Review XP (20%) - Active Accountability Penalties` (بدون کف صفر). امتیازات مثبت با رنگ سبز و جرائم/ترازهای منفی با رنگ قرمز نمایش داده می‌شوند.\n",
        "| رتبه | توسعه‌دهنده | وضعیت شناسه (Identity Status) | سطح تخصصی | شاخص کیفیت (KPI) | تسک زنده / تاریخی | زنده (Live) | تاریخی (Hist) | داوری سرپرست (۲۰٪) | پاسخگویی (Penalties) | تراز خالص (Net XP) | رزومه و کارنامه AI |",
        "| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |"
    ]
    if ranked:
        for i, st in enumerate(ranked, start=1):
            tier_label, _, _ = resolve_tier_badge(st["total_xp"])
            gh = st["github"]
            cid = st["citizen_id"]
            is_unclaimed = bool(st["is_unclaimed"])
            status_lbl = resolve_unclaimed_identity_label(gh, roster_map) if is_unclaimed else f"🟢 `Claimed {cid}`"
            prof_rel = build_profile_rel_path(cid, gh, is_unclaimed=is_unclaimed, prefix="./profiles")
            ht_cnt = len(st.get("historical_task_uids") or set()) or len(st.get("historical_deliveries", []))
            unique_live_tasks = len(
                st.get("unique_live_task_uids")
                or {str(c.get("task_uid") or "").strip().upper() for c in st.get("completed") or [] if c.get("task_uid")}
            )
            total_live_prs = len(st.get("completed") or [])
            kpi_type, kpi_score = compute_contributor_kpi(st)
            links = (
                f"[رزومه]({prof_rel})"
                if is_unclaimed
                else f"[رزومه]({prof_rel}) · [کارنامه‌های AI](./evaluations/{cid}/)"
            )
            lb.append(
                f"| {rank_medal(i)} | @{gh} | {status_lbl} | {tier_label} | `{kpi_type}: {kpi_score:.1f}/100` | `✅ {unique_live_tasks} Tasks ({total_live_prs} PRs) · 📜 {ht_cnt} HT-*` | {format_xp_mathjax(st['live_xp'])} | {format_xp_mathjax(st['historical_xp'])} | {format_xp_mathjax(st.get('supervisor_xp', 0.0))} | {format_xp_mathjax(st['penalty_xp'])} | {format_xp_mathjax(st['total_xp'])} | {links} |"
            )
    else:
        lb.append("| - | آماده ثبت اولین مجری تأییدشده در WORLD-OF-METARANG | - | - | - | - | - | - | - | - | 0 | - |")
    write_md("contributors/LEADERBOARD.md", "\n".join(lb) + "\n")

    ar = [
        "# 🧑‍💻 فهرست زنده متقاضیان و مجریان فعال | Live Active Roster & SLA Tracker\n",
        "به‌روزرسانی خودکار از طریق Webhook سازمان (`WORLD-OF-METARANG Governance App`) برای دستورات `/apply` و `/assign` و پایش خودکار مهلت زمانی (SLA).\n",
        "| شناسه تسک | مخزن | شناسه شهروندی | گیت‌هاب | تاریخ تخصیص | مهلت SLA |",
        "| :--- | :--- | :--- | :--- | :---: | :---: |"
    ]
    active = applicants.get("active_assignments", [])
    if active:
        for a in active:
            ar.append(f"| `{a['task_uid']}` | `{a['target_repo']}` | `{a['citizen_id']}` | @{a['github']} | {a.get('assigned_at', '-')} | {a.get('sla_due', '-')} |")
    else:
        ar.append("| - | آماده تخصیص تسک‌های تاییدشده (`status:approved`) با دستور `/apply` | - | - | - | - |")
    write_md("contributors/ACTIVE_ROSTER.md", "\n".join(ar) + "\n")

    # Write flat profiles: `contributors/profiles/HM-*.md` & `contributors/profiles/<login>.md`
    expected_profile_files = {"TEMPLATE-HM-xxxxxxx.md"}
    for st in ranked:
        rel_path = build_profile_rel_path(st["citizen_id"], st["github"], is_unclaimed=st["is_unclaimed"])
        write_md(rel_path, render_contributor_profile_markdown(st, roster_map=roster_map))
        expected_profile_files.add(os.path.basename(rel_path))

    # Prune any stale profile markdown files no longer in ranked set
    if os.path.isdir("contributors/profiles"):
        for fname in sorted(os.listdir("contributors/profiles")):
            full_p = os.path.join("contributors/profiles", fname)
            if os.path.isfile(full_p) and fname.endswith(".md") and fname not in expected_profile_files:
                os.remove(full_p)

    # Sync unified all-contributor leaderboard across root README.md AND all 6 docs/i18n translations
    readme_targets = [
        ("README.md", "en", "."),
        ("docs/i18n/README.fa.md", "fa", "../.."),
        ("docs/i18n/README.ar.md", "ar", "../.."),
        ("docs/i18n/README.ru.md", "ru", "../.."),
        ("docs/i18n/README.zh.md", "zh", "../.."),
        ("docs/i18n/README.tr.md", "tr", "../.."),
        ("docs/i18n/README.ja.md", "ja", "../.."),
    ]
    updated_readmes = 0
    for rpath, rlang, rprefix in readme_targets:
        if os.path.exists(rpath):
            comp_md = build_readme_developer_component(
                ranked,
                branch_titles,
                lang=rlang,
                rel_prefix=rprefix,
                roster_map=roster_map,
            )
            if sync_developer_ranking_into_readme(
                rpath,
                comp_md,
                doc_rev_iso=now_iso,
                doc_rev_tag="MR-PATH1-STEP4B-GOVERNANCE-STABILIZATION-AND-XP-RECALIBRATION",
            ):
                updated_readmes += 1

    print(
        f"Rebuilt all WORLD-OF-METARANG science pages ({total_repos} repos), unified leaderboard ({len(ranked)} contributors), flat profiles, contributors-xp.json, contributors-master-sheet.json, and {updated_readmes}/7 localized READMEs."
    )
    return {
        "completions": completions.get("completions", []),
        "contrib_stats": contrib_stats,
        "ranked": ranked,
        "branch_titles": branch_titles,
        "claim_result": claim_res,
        "recalibration_result": recal_res,
        "contributors_xp": contributors_xp_doc,
        "contributors_master_sheet": contributors_sheet_doc,
        "tasks_by_uid": {
            str(t.get("task_uid", "")).upper(): t
            for t in tasks_data.get("tasks", [])
            if t.get("task_uid")
        },
    }


def notify_latest_completion_from_ledger():
    webhook_url = os.environ.get("BALE_ROUTER_XP_WEBHOOK_URL", "").strip()
    hmac_secret = (
        os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
        or os.environ.get("XP_NOTIFY_HMAC_SECRET", "").strip()
    )
    if not webhook_url or not hmac_secret:
        print("Skipping optional post-resume XP Bale callback (BALE_ROUTER_XP_WEBHOOK_URL or XP_AWARD_HMAC_SECRET not set).")
        return {"ok": False, "skipped": True}

    taxonomy = load_json("schema/taxonomy-sciences.json")
    registry = load_json("schema/repo-registry.json")
    tasks_data = load_json("ledger/tasks-index.json")
    completions_data = load_json("ledger/verified-completions.json")
    completions_list = completions_data.get("completions", [])
    if not completions_list:
        print("No verified completions found; skipping XP Bale callback.")
        return {"ok": False, "skipped": True, "reason": "empty_completions"}

    historical_doc = load_json("ledger/historical-deliveries.json") if os.path.exists("ledger/historical-deliveries.json") else {"deliveries": []}
    supervisor_doc = load_json("ledger/supervisor-reviews.json") if os.path.exists("ledger/supervisor-reviews.json") else {"reviews": []}
    accountability_doc = load_json("ledger/accountability-log.json") if os.path.exists("ledger/accountability-log.json") else {"records": []}
    dual = compute_dual_ledger_stats(
        completions_data,
        historical_doc,
        accountability_doc,
        registry=registry,
        supervisor_doc=supervisor_doc,
    )
    repo_branch_map = dual["repo_branch_map"]
    contrib_stats = dual["contrib_stats"]
    ranked = dual["ranked"]

    branch_titles = dict(CANONICAL_BRANCH_TITLES)
    for br in taxonomy.get("branches", []):
        branch_titles[br["id"]] = {"fa": br["title_fa"], "en": br["title_en"]}

    tasks_by_uid = {
        str(t.get("task_uid", "")).upper(): t
        for t in tasks_data.get("tasks", [])
        if t.get("task_uid")
    }
    latest = dict(completions_list[-1])
    latest_repo = str(latest.get("target_repo", "")).strip().lower()
    if latest_repo in repo_branch_map:
        latest["science_branch"] = repo_branch_map[latest_repo]
    payload = build_xp_award_payload_for_completion(latest, contrib_stats, ranked, branch_titles, tasks_by_uid)
    res = post_signed_xp_award_callback(payload, webhook_url, hmac_secret)
    print(f"Post-resume signed XP callback result for {payload['delivery_id']}: {json.dumps(res, ensure_ascii=False)}")
    return res


def cli():
    parser = argparse.ArgumentParser(description="Rebuild WORLD-OF-METARANG science pages, unified leaderboard, flat profiles, and 7-language READMEs.")
    parser.add_argument("--notify-latest", action="store_true", help="Also send optional signed HMAC XP callback for latest completion after rebuild.")
    parser.add_argument("--notify-only", action="store_true", help="Only send optional signed HMAC XP callback for latest completion without rewriting files.")
    args = parser.parse_args()

    if args.notify_only:
        notify_latest_completion_from_ledger()
        return

    main()
    if args.notify_latest or os.environ.get("ENABLE_RESUME_BALE_CALLBACK") == "1":
        notify_latest_completion_from_ledger()


if __name__ == "__main__":
    cli()
