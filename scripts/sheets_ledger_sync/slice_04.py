"""Companion module slice_04 for sync_master_sheets_ledgers.py."""
from __future__ import annotations

from typing import Any
from pathlib import Path
import json
import re
from sheets_ledger_sync.slice_01 import BOILERPLATE_MARKERS, ORG_BASE, ROOT
def is_boilerplate_item(item: dict[str, Any]) -> bool:
    combined = f"{item.get('titleEn', '')}\n{item.get('summaryEn', '')}\n{item.get('summaryFa', '')}"
    return any(marker in combined for marker in BOILERPLATE_MARKERS)

def extract_handoff_evidence(repo_slugs: list[str], uid: str) -> dict[str, Any]:
    modules: list[str] = []
    criteria: list[str] = []
    handoff_en = ""
    handoff_fa = ""
    for slug in repo_slugs:
        rdir = ORG_BASE / slug
        if not rdir.is_dir():
            continue
        hfp = rdir / "docs" / "tasks" / uid / "README.md"
        if hfp.is_file():
            txt = hfp.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"`([a-zA-Z0-9_./:-]+(?:\.(?:js|mjs|ts|py|go|php|sol|yml|yaml|json|gs|md|sh)|/[a-zA-Z0-9_./:-]+))`", txt):
                modules.append(f"{slug}/{m.group(1)}" if "/" not in m.group(1) else m.group(1))
            for ln in txt.splitlines():
                t = ln.strip()
                if re.match(r"^(?:[-*]|\d+\.)\s+\S", t):
                    clean = re.sub(r"^(?:[-*]|\d+\.)\s+", "", t)
                    clean = re.sub(r"[*_`]", "", clean).strip()
                    if len(clean) >= 18:
                        criteria.append(clean[:190])
            parts = re.split(r"##\s*خلاصه فارسی", txt, maxsplit=1)
            en_sec = re.sub(r"^#.*$", "", parts[0], flags=re.MULTILINE).replace("## English Summary", "").strip()
            if en_sec and not handoff_en:
                handoff_en = " ".join(en_sec.split())[:600]
            if len(parts) > 1 and not handoff_fa:
                handoff_fa = " ".join(parts[1].strip().split())[:600]
    return {
        "modules": list(dict.fromkeys(modules))[:12],
        "criteria": list(dict.fromkeys(criteria))[:6],
        "handoff_en": handoff_en,
        "handoff_fa": handoff_fa,
    }

def extract_issue_signals(issue: dict[str, Any] | None) -> tuple[list[str], list[str]]:
    if not issue:
        return [], []
    body = re.sub(r"<!--[\s\S]*?-->", " ", str(issue.get("body") or ""))
    body = re.sub(r"```[\s\S]*?```", " ", body)
    mods = [
        m.group(1)
        for m in re.finditer(r"`([a-zA-Z0-9_./:-]+(?:\.(?:js|mjs|ts|py|go|php|sol|yml|yaml|json|gs|md|sh)|/[a-zA-Z0-9_./:-]+))`", body)
    ]
    crits = []
    for ln in body.splitlines():
        t = ln.strip()
        if re.match(r"^(?:[-*]|\d+\.)\s+\S", t):
            c = re.sub(r"^(?:[-*]|\d+\.)\s+", "", t)
            c = re.sub(r"^\[\s*[xX ]?\s*\]\s*", "", c)
            c = re.sub(r"[*_`]", "", c).strip()
            if len(c) >= 18 and not c.lower().startswith("closes world-of-metarang"):
                crits.append(c[:190])
    return list(dict.fromkeys(mods))[:12], list(dict.fromkeys(crits))[:6]

PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

def to_persian_digits(val: int | str) -> str:
    return str(val).translate(PERSIAN_DIGITS)

def resolve_active_repo_count(registry_path: Path | None = None, fallback: int = 40) -> int:
    path = registry_path or (ROOT / "schema" / "repo-registry.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        repos = data.get("repositories")
        if isinstance(repos, list) and repos:
            active = [r for r in repos if str(r.get("migration_status") or "active").lower() != "archived"]
            if active:
                return len(active)
        total = int(data.get("total_repositories") or 0)
        if total > 0:
            return total
    except Exception:
        pass
    return int(fallback)
