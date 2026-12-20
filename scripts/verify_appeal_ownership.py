#!/usr/bin/env python3
"""
CI Ownership & Integrity Guard for ledger/accountability-appeals.json.

Enforces that any Pull Request adding or modifying appeal records in
`ledger/accountability-appeals.json` is authored by the exact GitHub profile owner
(`github.event.pull_request.user.login == profile_owner_login`), except for
automated `[bot]` ledger rebuild commits. Also validates that every contested
incident in `incident_ids` belongs to `profile_owner_login` in
`ledger/accountability-log.json`.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_REMEDIES = {
    "ANNUL_PENALTY",
    "RECLASSIFY_BASELINE_OR_TEMPLATE",
    "RECALCULATE_WEIGHT",
}
ALLOWED_STATUSES = {
    "APPEAL_FILED_PENDING_AI_ARBITRATION",
    "UNDER_AI_ARBITRATION",
    "UPHELD_PENALTY_ANNULLED",
    "UPHELD_RECLASSIFIED",
    "UPHELD_REWEIGHTED",
    "REJECTED_PENALTY_MAINTAINED",
}
BOT_LOGIN_RE = re.compile(r"\[bot\]$", re.IGNORECASE)
CITIZEN_ID_RE = re.compile(r"^(HM-\d{4,10}|PENDING_CITIZEN_BINDING)$")


def normalize_login(raw):
    return str(raw or "").strip().lstrip("@").strip()


def is_bot_actor(login, actor_type=""):
    if str(actor_type or "").strip().lower() == "bot":
        return True
    clean = normalize_login(login)
    return bool(BOT_LOGIN_RE.search(clean))


def extract_incident_owners(accountability_doc):
    owners_by_incident = {}
    for rec in (accountability_doc or {}).get("records", []):
        inc_id = str(rec.get("incident_id") or "").strip().upper()
        if not inc_id:
            continue
        owners = set()
        author_login = normalize_login(
            rec.get("attributed_author_login")
            or (rec.get("responsible_author") or {}).get("github_login")
        )
        if author_login:
            owners.add(author_login.lower())

        pm = rec.get("preview_miss_reviewer") or {}
        pm_login = normalize_login(
            rec.get("preview_miss_reviewer_login")
            or (pm.get("github_login") if pm.get("applicable") else "")
        )
        if pm_login and (pm.get("applicable") or rec.get("preview_miss_reviewer_login")):
            owners.add(pm_login.lower())

        owners_by_incident[inc_id] = owners
    return owners_by_incident


def normalize_appeals_map(doc):
    if not isinstance(doc, dict):
        return {}
    appeals = doc.get("appeals", {})
    if isinstance(appeals, dict):
        return appeals
    if isinstance(appeals, list):
        return {
            str(item.get("appeal_id") or f"IDX-{idx}"): item
            for idx, item in enumerate(appeals)
            if isinstance(item, dict)
        }
    return {}


def validate_appeal_record_schema(appeal_id, rec, owners_by_incident):
    errors = []
    if not isinstance(rec, dict):
        return [f"{appeal_id}: appeal record must be an object"]

    required_fields = (
        "appeal_id",
        "incident_ids",
        "profile_owner_login",
        "citizen_id",
        "submitted_by_github_id",
        "submitted_at_utc",
        "contested_xp",
        "defense_statement",
        "evidence_links",
        "requested_remedy",
        "status",
        "smart_arbitration_verdict",
    )
    for field in required_fields:
        if field not in rec:
            errors.append(f"{appeal_id}: missing required field `{field}`")

    owner = normalize_login(rec.get("profile_owner_login"))
    if not owner:
        errors.append(f"{appeal_id}: profile_owner_login is empty")

    cid = str(rec.get("citizen_id") or "")
    if not CITIZEN_ID_RE.match(cid):
        errors.append(f"{appeal_id}: invalid citizen_id `{cid}`")

    if rec.get("requested_remedy") not in ALLOWED_REMEDIES:
        errors.append(f"{appeal_id}: invalid requested_remedy `{rec.get('requested_remedy')}`")

    if rec.get("status") not in ALLOWED_STATUSES:
        errors.append(f"{appeal_id}: invalid status `{rec.get('status')}`")

    stmt = str(rec.get("defense_statement") or "").strip()
    if len(stmt) < 10:
        errors.append(f"{appeal_id}: defense_statement must be at least 10 characters")

    verdict = rec.get("smart_arbitration_verdict")
    if not isinstance(verdict, dict) or not {"council_votes", "had_e_tasar_quorum", "final_ruling"}.issubset(verdict.keys()):
        errors.append(f"{appeal_id}: invalid smart_arbitration_verdict structure")

    inc_ids = rec.get("incident_ids")
    if not isinstance(inc_ids, list) or not inc_ids:
        errors.append(f"{appeal_id}: incident_ids must be a non-empty list")
    else:
        for inc_raw in inc_ids:
            inc_id = str(inc_raw or "").strip().upper()
            valid_owners = owners_by_incident.get(inc_id)
            if not valid_owners:
                errors.append(f"{appeal_id}: incident `{inc_id}` not found in accountability-log.json")
            elif owner and owner.lower() not in valid_owners:
                errors.append(
                    f"{appeal_id}: profile_owner_login `@{owner}` does not own incident `{inc_id}` "
                    f"(valid owners: {sorted(valid_owners)})"
                )

    return errors


def verify_appeals_change(base_appeals_doc, head_appeals_doc, accountability_doc, pr_author, pr_author_type=""):
    owners_by_incident = extract_incident_owners(accountability_doc)
    base_map = normalize_appeals_map(base_appeals_doc)
    head_map = normalize_appeals_map(head_appeals_doc)

    errors = []
    changed_ids = []
    actor_is_bot = is_bot_actor(pr_author, pr_author_type)
    clean_actor = normalize_login(pr_author)

    # Validate every appeal record present in HEAD
    for appeal_id, rec in head_map.items():
        errors.extend(validate_appeal_record_schema(appeal_id, rec, owners_by_incident))
        if base_map.get(appeal_id) != rec:
            changed_ids.append(appeal_id)

    # Detect unauthorized deletions of existing appeal records by non-owners
    for appeal_id, prev_rec in base_map.items():
        if appeal_id not in head_map:
            changed_ids.append(appeal_id)
            prev_owner = normalize_login((prev_rec or {}).get("profile_owner_login"))
            if not actor_is_bot and prev_owner.lower() != clean_actor.lower():
                errors.append(
                    f"⛔ رد خودکار: حذف رکورد اعتراض `{appeal_id}` متعلق به `@{prev_owner}` توسط `@{clean_actor}` مجاز نیست."
                )

    # Enforce strict PR author == profile_owner_login for all added/modified appeals (except [bot])
    for appeal_id in changed_ids:
        rec = head_map.get(appeal_id)
        if not isinstance(rec, dict):
            continue
        owner = normalize_login(rec.get("profile_owner_login"))
        if not actor_is_bot:
            if not clean_actor:
                errors.append(
                    f"⛔ رد خودکار: شناسه نویسنده PR برای تغییر اعتراض `{appeal_id}` مشخص نیست."
                )
            elif clean_actor.lower() != owner.lower():
                errors.append(
                    f"⛔ رد خودکار: ثبت یا ویرایش دفاعیه `{appeal_id}` فقط با حساب گیت‌هاب صاحب کارنامه "
                    f"(`@{owner}`) مجاز است؛ نویسنده PR: `@{clean_actor}`."
                )

    return {
        "ok": len(errors) == 0,
        "changed_appeal_ids": changed_ids,
        "actor": clean_actor,
        "actor_is_bot": actor_is_bot,
        "errors": errors,
    }


def load_git_json(ref, rel_path):
    try:
        out = subprocess.check_output(
            ["git", "show", f"{ref}:{rel_path}"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return json.loads(out)
    except Exception:
        return {"appeals": {}}


def main():
    parser = argparse.ArgumentParser(description="Verify owner-only authorship for accountability appeals ledger PRs.")
    parser.add_argument("--base-ref", default=os.environ.get("APPEAL_BASE_REF", "origin/main"))
    parser.add_argument("--appeals-path", default="ledger/accountability-appeals.json")
    parser.add_argument("--accountability-path", default="ledger/accountability-log.json")
    parser.add_argument("--pr-author", default=os.environ.get("PR_AUTHOR", os.environ.get("GITHUB_ACTOR", "")))
    parser.add_argument("--pr-author-type", default=os.environ.get("PR_AUTHOR_TYPE", ""))
    args = parser.parse_args()

    appeals_file = Path(args.appeals_path)
    acc_file = Path(args.accountability_path)
    if not appeals_file.is_file():
        print(f"ERROR: Missing {appeals_file}", file=sys.stderr)
        sys.exit(1)
    if not acc_file.is_file():
        print(f"ERROR: Missing {acc_file}", file=sys.stderr)
        sys.exit(1)

    head_appeals = json.loads(appeals_file.read_text(encoding="utf-8"))
    acc_doc = json.loads(acc_file.read_text(encoding="utf-8"))
    base_appeals = load_git_json(args.base_ref, args.appeals_path)

    result = verify_appeals_change(
        base_appeals,
        head_appeals,
        acc_doc,
        pr_author=args.pr_author,
        pr_author_type=args.pr_author_type,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["ok"]:
        for err in result["errors"]:
            print(f"::error::{err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
