"""Companion module slice_05 for rebuild_ledgers.py."""
from __future__ import annotations

import os
from ledger_rebuilder.slice_01 import is_valid_citizen_id, normalize_github_login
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
