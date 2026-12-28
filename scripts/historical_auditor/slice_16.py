"""Companion module slice_16 for deep_historical_tasks_auditor.py."""
from __future__ import annotations

from typing import Any
import json
import pathlib
import re
def validate_catalog_invariants(catalog_doc: dict[str, Any]) -> list[str]:
    """Validates core mathematical & schema invariants on the generated catalog."""
    errors: list[str] = []
    seen_uids: set[str] = set()
    for t in catalog_doc.get("tasks", []):
        uid = t.get("historical_task_uid", "")
        if not re.fullmatch(r"HT-[A-Z0-9]+-[0-9]{4,}", uid):
            errors.append(f"Invalid HT UID: {uid}")
        if uid in seen_uids:
            errors.append(f"Duplicate HT UID: {uid}")
        seen_uids.add(uid)
        if t.get("evolution_ready_anchor") != f"Evolves-From: {uid}":
            errors.append(f"Mismatched evolution_ready_anchor on {uid}")
        if t.get("reverted_net_zero"):
            if float(t.get("effective_pool_xp", 0)) != 0.0:
                errors.append(f"Reverted task {uid} has non-zero pool XP")
        if t.get("mass_format_capped") and not t.get("reverted_net_zero"):
            if t.get("tier") != "L1" or float(t.get("raw_base_xp", 0)) > 150.0:
                errors.append(f"Mass-format task {uid} exceeds L1 cap")
        contribs = t.get("contributors") or []
        if contribs:
            pct_sum = round(sum(float(c.get("share_pct", 0)) for c in contribs), 2)
            if abs(pct_sum - 100.0) > 0.02:
                errors.append(f"Share % sum != 100.0 on {uid}: {pct_sum}")
            awd_sum = round(sum(float(c.get("awarded_xp", 0)) for c in contribs), 1)
            if abs(awd_sum - float(t.get("effective_pool_xp", 0))) > 0.2:
                errors.append(f"Awarded XP sum mismatch on {uid}: {awd_sum} vs {t.get('effective_pool_xp')}")
        sups = t.get("supervisor_reviews") or []
        if sups:
            pct_sup = round(sum(float(s.get("bonus_pct", 0)) for s in sups), 2)
            if pct_sup > 20.02:
                errors.append(f"Supervisor bonus > 20% on {uid}: {pct_sup}")
            if t.get("accountability_incidents"):
                for s in sups:
                    if float(s.get("awarded_xp", 0)) != 0.0:
                        errors.append(f"Faulty PR {uid} granted non-zero supervisor bonus")
    for slug, rs in (catalog_doc.get("repositories_summary") or {}).items():
        rec = rs.get("contributor_reconciliation") or {}
        missing = rec.get("missing_human_contributors") or []
        if missing:
            errors.append(f"Repo {slug} has missing origin/main human contributors: {missing}")
    return errors

def write_json(path: pathlib.Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
