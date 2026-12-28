"""Companion module slice_08 for rebuild_ledgers.py."""
from __future__ import annotations

import hashlib
import hmac
import re
import time
from ledger_rebuilder.slice_01 import GITHUB_ORG
from ledger_rebuilder.slice_03 import build_resume_url, resolve_level_progress
from ledger_rebuilder.slice_04 import build_xp_delivery_id
def _extract_pr_key(repo_slug, pr_url=None, pr_number=None):
    clean_repo = re.sub(r"^WORLD-OF-METARANG/", "", str(repo_slug or ""), flags=re.IGNORECASE).strip().lower()
    if pr_number is not None:
        return (clean_repo, int(pr_number))
    m = re.search(r"/pull/(\d+)", str(pr_url or ""), flags=re.IGNORECASE)
    if m:
        return (clean_repo, int(m.group(1)))
    return None

def build_xp_award_payload_for_completion(completion, contrib_stats, ranked, branch_titles, tasks_by_uid=None):
    cid = str(completion.get("citizen_id", "HM-PENDING")).strip().upper()
    st = contrib_stats[cid]
    rank_idx = next((idx for idx, item in enumerate(ranked, start=1) if str(item.get("citizen_id", "")).upper() == cid), len(ranked) or 1)
    total_xp = round(float(st["total_xp"]), 1)
    prog = resolve_level_progress(total_xp)

    repo_slug = str(completion.get("target_repo", "task-hub")).strip()
    task_uid = str(completion.get("task_uid", "UNKNOWN")).strip().upper()
    branch_id = str(completion.get("science_branch", "devops-cybersecurity")).strip()
    br_info = branch_titles.get(branch_id, {"fa": branch_id, "en": branch_id})
    pr_or_issue_url = str(completion.get("pr_url") or completion.get("issue_url") or f"https://github.com/{GITHUB_ORG}/{repo_slug}").strip()
    task_meta = (tasks_by_uid or {}).get(task_uid, {})
    activity_title = str(completion.get("activity_title") or task_meta.get("title") or f"{task_uid} ({repo_slug})").strip()
    rel = completion.get("reliability_100", 95)
    rounds = completion.get("review_rounds", 0)

    return {
        "schema_version": "1.1.0",
        "delivery_id": build_xp_delivery_id(repo_slug, pr_or_issue_url, task_uid),
        "event_source": "resume_rebuild",
        "repo_slug": repo_slug,
        "task_uid": task_uid,
        "activity_title": activity_title,
        "xp_awarded": round(float(completion.get("final_score", 0.0)), 1),
        "base_score": round(float(completion.get("base_score", 0.0)), 1),
        "q_exec": round(float(completion.get("q_exec", 1.0)), 2),
        "gamma_multiplier": round(float(completion.get("gamma_multiplier", 1.0)), 2),
        "review_quality_note": f"{rounds} دور اصلاح · اعتبار {rel}/100",
        "github_login": str(completion.get("github") or st.get("github") or "contributor").lstrip("@"),
        "citizen_id": cid,
        "total_xp": total_xp,
        "developer_level": prog["developer_level"],
        "tier_slug": prog["tier_slug"],
        "leaderboard_rank": int(rank_idx),
        "total_contributors": int(len(ranked)),
        "next_level_label": prog["next_level_label"],
        "next_level_xp_threshold": prog["next_level_xp_threshold"],
        "xp_to_next_level": prog["xp_to_next_level"],
        "progress_ratio": prog["progress_ratio"],
        "delivered_tasks_count": int(
            len(
                st.get("unique_live_task_uids")
                or {str(c.get("task_uid") or "").strip().upper() for c in st.get("completed") or [] if c.get("task_uid")}
            )
            or len(st["completed"])
        ),
        "delivered_prs_count": int(len(st["completed"])),
        "science_branch": branch_id,
        "science_branch_fa": br_info["fa"],
        "science_branch_en": br_info["en"],
        "branch_xp": round(float(st["branches"].get(branch_id, 0.0)), 1),
        "resume_url": build_resume_url(cid),
        "pr_or_issue_url": pr_or_issue_url,
    }

def sign_xp_award_payload(raw_body_bytes, secret, timestamp=None):
    ts_str = str(int(time.time()) if timestamp is None else int(timestamp))
    signing_input = ts_str.encode("utf-8") + b"." + raw_body_bytes
    digest = hmac.new(str(secret).encode("utf-8"), signing_input, hashlib.sha256).hexdigest()
    return ts_str, f"sha256={digest}"

METARANG_USER_AGENT = "MetaRang-Governance-Engine/2.3 (+https://github.com/WORLD-OF-METARANG/task-hub)"
