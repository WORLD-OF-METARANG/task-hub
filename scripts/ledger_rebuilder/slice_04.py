"""Companion module slice_04 for rebuild_ledgers.py."""
from __future__ import annotations

import re
from ledger_rebuilder.slice_01 import GITHUB_ORG, HUB_REPO
from ledger_rebuilder.slice_03 import build_profile_rel_path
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
