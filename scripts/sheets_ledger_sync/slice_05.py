"""Companion module slice_05 for sync_master_sheets_ledgers.py."""
from __future__ import annotations

from typing import Any
from pathlib import Path
import json
import re
import subprocess
from sheets_ledger_sync.slice_01 import ORG, ORG_BASE
def fetch_recent_hub_issues(min_issue: int = 74) -> dict[str, dict[str, Any]]:
    try:
        proc = subprocess.run(
            ["gh", "api", "--paginate", f"repos/{ORG}/task-hub/issues?state=all&per_page=100"],
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            return {}
        raw = proc.stdout.decode("utf-8", "replace").strip()
        dec = json.JSONDecoder()
        idx = 0
        items: list[dict[str, Any]] = []
        while idx < len(raw):
            while idx < len(raw) and raw[idx].isspace():
                idx += 1
            if idx >= len(raw):
                break
            chunk, idx = dec.raw_decode(raw, idx)
            if isinstance(chunk, list):
                items.extend(chunk)
        by_uid: dict[str, dict[str, Any]] = {}
        for it in items:
            if "pull_request" in it or int(it.get("number", 0)) < min_issue:
                continue
            m = re.search(r"\[([A-Z0-9][A-Z0-9-]{2,35})\]", str(it.get("title") or ""), flags=re.IGNORECASE)
            if m:
                by_uid[m.group(1).upper()] = it
        return by_uid
    except Exception:
        return {}

def resolve_discussion_category_id(category_slug: str, categories_path: Path | None = None) -> str | None:
    slug = str(category_slug or "").strip().lower()
    if not slug:
        return None
    fp = categories_path or (ORG_BASE / "metarang-media" / "config" / "discussion-categories.json")
    if fp.is_file():
        try:
            cfg = json.loads(fp.read_text(encoding="utf-8"))
            cat_id = (cfg.get("categories") or {}).get(slug)
            if cat_id:
                return str(cat_id)
        except Exception:
            pass
    return None

def normalize_completed_task_item(item: dict[str, Any]) -> bool:
    is_completed = (
        str(item.get("eventKind") or "").upper() == "TASK_DELIVERY"
        or str(item.get("badgePrefix") or "").upper() == "COMPLETED"
        or str(item.get("categorySlug") or "").lower() == "task-deliveries"
        or float(item.get("finalXp") or 0) > 0
    )
    if not is_completed:
        return False
    changed = False
    if str(item.get("categorySlug") or "").lower() != "task-deliveries":
        item["categorySlug"] = "task-deliveries"
        changed = True
    if str(item.get("badgePrefix") or "").upper() != "COMPLETED":
        item["badgePrefix"] = "COMPLETED"
        changed = True
    if str(item.get("eventKind") or "").upper() != "TASK_DELIVERY":
        item["eventKind"] = "TASK_DELIVERY"
        changed = True
    uid = str(item.get("uid") or "").strip().upper()
    title_en = str(item.get("titleEn") or "").strip()
    if title_en and not title_en.startswith("[COMPLETED]"):
        clean_en = re.sub(r"^\[(?:OPEN TASK|COMPLETED|TASK DELIVERY)\]\s*", "", title_en, flags=re.IGNORECASE).strip()
        if uid and not clean_en.upper().startswith(uid):
            clean_en = f"{uid}: {clean_en}"
        item["titleEn"] = f"[COMPLETED] {clean_en}"[:220]
        changed = True
    title_fa = str(item.get("titleFa") or "").strip()
    if title_fa and not title_fa.startswith("[تکمیل‌شده]"):
        clean_fa = re.sub(r"^\[(?:تسک باز|تکمیل‌شده|تحویل تسک)\]\s*", "", title_fa).strip()
        if uid and not clean_fa.startswith(f"[{uid}]"):
            clean_fa = f"[{uid}] {clean_fa}"
        item["titleFa"] = f"[تکمیل‌شده] {clean_fa}"[:220]
        changed = True
    return changed
