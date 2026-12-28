"""Companion module slice_03 for rebuild_ledgers.py."""
from __future__ import annotations

from ledger_rebuilder.slice_01 import GITHUB_ORG, HUB_REPO, is_valid_citizen_id, normalize_github_login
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
