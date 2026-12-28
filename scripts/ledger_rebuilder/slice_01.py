"""Companion module slice_01 for rebuild_ledgers.py."""
from __future__ import annotations

import json
import os
from urllib.parse import quote, urlencode
import re
README_START_MARKER = "<!-- METARANG-DEVELOPER-RANKING:START -->"

README_END_MARKER = "<!-- METARANG-DEVELOPER-RANKING:END -->"

GITHUB_ORG = "WORLD-OF-METARANG"

HUB_REPO = "task-hub"

APPEAL_PENDING_STATUS_FA = "⚖️ اعتراض مستند ثبت‌شده — در صف رسیدگی داوران هوشمند حاکمیتی"

VALID_CITIZEN_ID_RE = re.compile(r"^HM-\d{4,10}$")

SEVERITY_BASE_PENALTIES = {"CRITICAL": -800.0, "HIGH": -400.0, "MEDIUM": -150.0}

HISTORICAL_TIER_BASE_XP = {"L1": 150.0, "L2": 350.0, "L3": 700.0, "L4": 1200.0}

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
