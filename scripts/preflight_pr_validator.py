#!/usr/bin/env python3
"""Offline PR Title & HUB-META / Citizen-ID / DCO-License Preflight Validator (<= 115 LOC)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
CC_TITLE_RE = re.compile(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9._/-]+\))?!?:\s+.+", re.IGNORECASE)
CID_RE = re.compile(r"\*?\*?Citizen-ID:?\*?\*?:?\s*`?(HM-\d{4,10}|BOT-1001)`?", re.IGNORECASE)
DCO_CHECKED_RE = re.compile(r"-\s*\[x\]\s+(?:\*\*)?DCO Sign-Off", re.IGNORECASE)
LIC_CHECKED_RE = re.compile(r"-\s*\[x\]\s+(?:\*\*)?License Agreement", re.IGNORECASE)
UID_LINE_RE = re.compile(r"\*?\*?Task-UIDs?:?\*?\*?:?\s*([^\n\r]+)", re.IGNORECASE)
UID_TOKEN_RE = re.compile(r"\b(?:EP|MR)-[A-Z0-9-]+\b", re.IGNORECASE)
MISSING_HASH_RE = re.compile(r"(?:Closes|Fixes|Resolves|Refs)\s+(?:WORLD-OF-METARANG/)?([a-z0-9._-]*[a-z][a-z0-9._-]*)(\d+)\b", re.IGNORECASE)
ISSUE_LINK_RE = re.compile(r"(Closes|Fixes|Resolves|Refs)\s+\[?(?:(?:WORLD-OF-METARANG/)?([a-z0-9._-]+))?#(\d+)\]?", re.IGNORECASE)


def validate_pr_governance_metadata(
    pr_title: str, pr_body: str, pr_author: str = "", target_repo: str = "", roster_path: Path | None = None,
) -> dict[str, Any]:
    title, body, login = str(pr_title or "").strip(), str(pr_body or ""), str(pr_author or "").strip().lower()
    errors: list[str] = []
    if not CC_TITLE_RE.match(title):
        errors.append("INVALID_CONVENTIONAL_TITLE: PR title must start with feat/fix/docs/refactor/chore/test/ci/etc.")
    cid_m = CID_RE.search(body)
    cid = cid_m.group(1).upper() if cid_m else ""
    is_bot1001 = login == "metarang-bot-1001[bot]"
    if cid == "BOT-1001" and login and not is_bot1001:
        errors.append("BOT_1001_SPOOF_VETO: Citizen-ID BOT-1001 is reserved exclusively for metarang-bot-1001[bot].")
    elif is_bot1001 and cid != "BOT-1001":
        errors.append("AUTON_01_MISMATCH: metarang-bot-1001[bot] PRs must declare Citizen-ID: BOT-1001.")
    elif not cid or cid == "HM-0000000":
        errors.append("MISSING_CITIZEN_ID: Valid Citizen-ID (e.g. HM-2000001) is required in PR body.")
    elif login and cid != "BOT-1001":
        rp = roster_path or (HUB_ROOT / "schema/citizen-roster.json")
        if rp.is_file():
            citizens = (json.loads(rp.read_text(encoding="utf-8")).get("citizens") or [])
            by_cid = next((c for c in citizens if str(c.get("citizen_id") or "").upper() == cid), None)
            by_login = next((c for c in citizens if str(c.get("github_login") or "").lower() == login), None)
            if by_cid and by_cid.get("anti_spoof_locked") is not False and str(by_cid.get("github_login") or "").lower() != login:
                errors.append(f"ID_SPOOF_VETO: {cid} belongs to @{by_cid.get('github_login')}, not @{pr_author}.")
            elif by_login and by_login.get("citizen_id") and str(by_login.get("status") or "").upper() in ("CLAIMED", "ROSTER_VERIFIED") and str(by_login["citizen_id"]).upper() != cid:
                errors.append(f"ID_SPOOF_VETO: @{pr_author} is registered as {by_login['citizen_id']}, cannot claim {cid}.")
    if not DCO_CHECKED_RE.search(body) or not LIC_CHECKED_RE.search(body):
        errors.append("MISSING_CHECKBOXES: Both '- [x] **DCO Sign-Off:**' and '- [x] **License Agreement:**' must be checked.")
    uid_m = UID_LINE_RE.search(body)
    uids = [u.upper() for u in UID_TOKEN_RE.findall(uid_m.group(1))] if uid_m else [u.upper() for u in UID_TOKEN_RE.findall(body)][:1]
    if not uids:
        errors.append("MISSING_TASK_UID: At least one valid Task-UID (MR-* or EP-*) must be declared.")
    bad_ref = MISSING_HASH_RE.search(body)
    if bad_ref:
        errors.append(f"MISSING_HASH_ISSUE_REF: '{bad_ref.group(0)}' is missing '#' before issue number.")
    links = [(m.group(1).capitalize(), (m.group(2) or target_repo or "task-hub"), int(m.group(3))) for m in ISSUE_LINK_RE.finditer(body)]
    if not links:
        errors.append("MISSING_LINKED_ISSUE: At least one Closes/Fixes/Resolves/Refs ...#<num> reference is required.")
    closes = [lk for lk in links if lk[0] in ("Closes", "Fixes", "Resolves")]
    if len(uids) > 1 and closes and len(closes) != len(uids):
        errors.append(f"TASK_UID_CLOSES_PARITY: Declared {len(uids)} Task-UIDs but {len(closes)} closing issue links.")
    return {"valid": len(errors) == 0, "errors": errors, "citizen_id": cid, "task_uids": uids, "linked_issues": [f"{r}#{n}" for _, r, n in links]}


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate MetaRang PR Title & HUB-META Governance Checklist offline.")
    ap.add_argument("--pr-title", required=True)
    ap.add_argument("--pr-body", default="")
    ap.add_argument("--pr-body-file", default="")
    ap.add_argument("--pr-author", default="")
    ap.add_argument("--target-repo", default="task-hub")
    args = ap.parse_args()
    body = Path(args.pr_body_file).read_text(encoding="utf-8") if args.pr_body_file else args.pr_body
    res = validate_pr_governance_metadata(args.pr_title, body, pr_author=args.pr_author, target_repo=args.target_repo)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
