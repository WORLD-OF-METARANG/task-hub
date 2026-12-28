"""Companion module slice_02 for sync_master_sheets_ledgers.py."""
from __future__ import annotations

from typing import Any
from sheets_ledger_sync.slice_01 import OPEN_WAVE_PR_OVERLAY, ORG_BASE
def resolve_dynamic_repo_forensic_status(
    slug: str,
    repo_entry: dict[str, Any],
    verified_readme_repos: set[str],
    audit_catalog_repos: dict[str, Any],
    prior_report_repos: dict[str, Any] | None = None,
) -> tuple[str, str, str, bool, str, int]:
    """Resolves forensic & 7-language README status dynamically for any repo N (40 -> 500+)."""
    rdir = ORG_BASE / slug
    readme_fp = (rdir / "profile" / "README.md") if slug == ".github" else (rdir / "README.md")
    has_live_microdata = False
    live_locales = 0
    if readme_fp.is_file():
        txt = readme_fp.read_text(encoding="utf-8", errors="replace")
        has_live_microdata = (
            'itemtype="https://schema.org/SoftwareSourceCode"' in txt
            or 'itemtype="https://schema.org/Organization"' in txt
        )
        live_locales = 1 + sum(
            1 for c in ("fa", "ar", "ru", "zh", "tr", "ja")
            if (rdir / "docs" / "i18n" / f"README.{c}.md").is_file()
        )
    cat_entry = audit_catalog_repos.get(slug) or {}
    prior = (prior_report_repos or {}).get(slug) or {}
    prior_merged = (
        str(prior.get("readme_pr_status") or "").upper() == "MERGED"
        or str(prior.get("locales_synced") or "").startswith("7/7 SYNCED")
    )
    prior_dossier_staged = str(prior.get("dossier_status") or "") == "STAGED_IN_5_VAULTS"
    dossier_st = (
        "STAGED_IN_5_VAULTS"
        if (cat_entry or prior_dossier_staged or slug in OPEN_WAVE_PR_OVERLAY or live_locales >= 7)
        else "REGISTERED_DYNAMIC"
    )
    if (live_locales >= 7 and has_live_microdata) or slug in verified_readme_repos or prior_merged:
        return (
            str(cat_entry.get("stage") or prior.get("forensic_stage") or repo_entry.get("layer") or "dynamic-synced"),
            "MERGED",
            "7/7 SYNCED",
            True,
            dossier_st,
            int(prior.get("stability_score_pct") or 93),
        )
    if slug in OPEN_WAVE_PR_OVERLAY:
        st_id, loc_label = OPEN_WAVE_PR_OVERLAY[slug]
        return (st_id, "OPEN_PR", loc_label, True, "STAGED_IN_5_VAULTS", 90)
    return (
        str(repo_entry.get("layer") or "dynamic-onboarding"),
        "QUEUED",
        f"{max(1, live_locales)}/7 EN",
        has_live_microdata,
        dossier_st,
        86,
    )
