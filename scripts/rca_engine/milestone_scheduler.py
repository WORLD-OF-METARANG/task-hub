"""Idempotent Milestone Scheduler, Master/Sub-Issue Synthesizer & Git Ledger Writer (GOV-RCA-12)."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import HUB_REPO, HUB_ROOT, ORG_NAME
from .github_client import gh_request
from .signal_collector import load_active_repo_registry
from .templates import build_bilingual_ack_comment, build_master_issue_body, build_sub_issue_body

LEDGER_PATH = HUB_ROOT / "ledger" / "rca-triage-ledger.json"
DOMAIN_BY_LAYER = {
    "frontend": "domain:nextjs",
    "backend": "domain:backend",
    "blockchain": "domain:web3",
    "ai": "domain:ai-mcp",
    "3d": "domain:3d",
}


def load_triage_ledger(ledger_path: Path = LEDGER_PATH) -> dict[str, Any]:
    if ledger_path.is_file():
        return json.loads(ledger_path.read_text(encoding="utf-8"))
    return {
        "schema_version": "1.0.0",
        "law_id": "GOV-RCA-12",
        "storage_plane": "git-only-zero-kv",
        "kv_writes_count": 0,
        "updated_at": None,
        "records": {},
    }


def save_triage_ledger(ledger: dict[str, Any], ledger_path: Path = LEDGER_PATH) -> None:
    ledger["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ledger["kv_writes_count"] = 0
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def ensure_sla_milestone(
    repo: str,
    severity: str,
    sla_hours: int,
    token: str,
    *,
    now_utc: datetime | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Idempotently create or reuse a GitHub Milestone with SLA due_on timestamp."""
    due_on = ((now_utc or datetime.now(timezone.utc)) + timedelta(hours=sla_hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    title = f"GOV-RCA-12 {severity} Remediation ({sla_hours}h SLA)"
    description = (
        f"Autonomous GOV-RCA-12 Stage-First remediation milestone ({severity}, {sla_hours}h SLA): "
        "M1 staging + CI-05 -> M2 Dokploy Stage + k6 AUD-05 -> M3 main Promotion & Reporter Verification."
    )
    if dry_run:
        return {"repo": repo, "number": 0, "title": title, "due_on": due_on, "url": f"https://github.com/{ORG_NAME}/{repo}/milestones", "dry_run": True}

    status, existing = gh_request("GET", f"repos/{ORG_NAME}/{repo}/milestones?state=open&per_page=50", token)
    if status == 200 and isinstance(existing, list):
        for m in existing:
            if str(m.get("title") or "") == title:
                return {
                    "repo": repo, "number": int(m["number"]), "title": m["title"],
                    "due_on": m.get("due_on") or due_on,
                    "url": m.get("html_url") or f"https://github.com/{ORG_NAME}/{repo}/milestone/{m['number']}",
                    "reused": True,
                }

    c_status, created = gh_request(
        "POST", f"repos/{ORG_NAME}/{repo}/milestones", token,
        {"title": title, "state": "open", "description": description, "due_on": due_on},
    )
    if c_status not in {200, 201}:
        return {"repo": repo, "number": None, "title": title, "due_on": due_on, "error": created}
    return {
        "repo": repo, "number": int(created["number"]), "title": created["title"],
        "due_on": created.get("due_on") or due_on,
        "url": created.get("html_url") or f"https://github.com/{ORG_NAME}/{repo}/milestone/{created['number']}",
        "reused": False,
    }


def _find_existing_master_issue(task_uid: str, rca_id: str, token: str) -> dict[str, Any] | None:
    status, issues = gh_request("GET", f"repos/{ORG_NAME}/{HUB_REPO}/issues?state=all&per_page=50", token)
    if status == 200 and isinstance(issues, list):
        for ex in issues:
            if f"[{task_uid}]" in str(ex.get("title") or "") or f"METARANG-RCA-ID:{rca_id}" in str(ex.get("body") or ""):
                return ex
    return None


def schedule_rca_escalation(
    candidate: dict[str, Any],
    blueprint: dict[str, Any],
    ledger: dict[str, Any],
    *,
    token: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Idempotently synthesize Milestone, Master Issue, native Sub-Issues & 1 bilingual ack comment."""
    gh_token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    rca_id, issue, task_uid = candidate["rca_id"], candidate["issue"], blueprint["task_uid"]
    if rca_id in (ledger.get("records") or {}):
        return {"rca_id": rca_id, "status": "SKIPPED_ALREADY_IN_LEDGER"}

    hub_ms = ensure_sla_milestone(HUB_REPO, candidate["severity"], candidate["sla_hours"], gh_token, dry_run=dry_run)
    repo_ms = ensure_sla_milestone(issue["repo"], candidate["severity"], candidate["sla_hours"], gh_token, dry_run=dry_run)

    if not dry_run:
        existing_master = _find_existing_master_issue(task_uid, rca_id, gh_token)
        if existing_master:
            return {"rca_id": rca_id, "status": "SKIPPED_EXISTING_MASTER_ISSUE", "master_issue_url": existing_master.get("html_url")}

    master_title = f"[{task_uid}] RCA ({candidate['severity']}): {issue['title'][:90]} | رزومه بین الملل متن باز"
    master_body = build_master_issue_body(candidate, blueprint, hub_ms)
    reg_by_name = {r["name"]: r for r in load_active_repo_registry()}
    layer = str((reg_by_name.get(issue["repo"]) or {}).get("layer") or "backend")
    rep_prof = candidate.get("reporter_profile") or issue.get("reporter_profile") or {}
    assoc = str(issue.get("author_association") or "").strip().upper()
    is_verified_member = bool(rep_prof.get("citizen_id") or rep_prof.get("is_verified_inspector") or str(rep_prof.get("claim_status") or "").lower() == "verified" or assoc in {"OWNER", "MEMBER", "COLLABORATOR"} or candidate.get("bot1001_verified"))
    stage_lbl = "stage:in-progress" if is_verified_member else "stage:triage"
    master_labels = ["bug", DOMAIN_BY_LAYER.get(layer, "domain:devops"), "tier:L3-advanced", "track:open-source", "tech:aligned", stage_lbl]
    if len(blueprint["execution_order_upstream_first"]) > 1:
        master_labels.append("cross:dual-repo")

    if dry_run:
        return {
            "rca_id": rca_id, "task_uid": task_uid, "status": "DRY_RUN_PLANNED",
            "master_title": master_title, "hub_milestone": hub_ms, "repo_milestone": repo_ms,
            "upstream_repos": blueprint["upstream_candidates"],
        }

    master_payload: dict[str, Any] = {"title": master_title, "body": master_body, "labels": master_labels}
    if hub_ms.get("number"):
        master_payload["milestone"] = hub_ms["number"]
    m_status, master_res = gh_request("POST", f"repos/{ORG_NAME}/{HUB_REPO}/issues", gh_token, master_payload)
    if m_status not in {200, 201}:
        raise RuntimeError(f"Failed creating Master Issue {task_uid}: {master_res}")
    master_num, master_url = int(master_res["number"]), str(master_res["html_url"])

    if repo_ms.get("number"):
        gh_request("PATCH", f"repos/{ORG_NAME}/{issue['repo']}/issues/{issue['number']}", gh_token, {"milestone": repo_ms["number"]})
    if issue.get("database_id"):
        gh_request("POST", f"repos/{ORG_NAME}/{HUB_REPO}/issues/{master_num}/sub_issues", gh_token, {"sub_issue_id": int(issue["database_id"])})

    sub_issues_created: list[dict[str, Any]] = []
    for up_repo in blueprint["upstream_candidates"]:
        up_ms = ensure_sla_milestone(up_repo, candidate["severity"], candidate["sla_hours"], gh_token, dry_run=False)
        sub_payload: dict[str, Any] = {
            "title": f"[{task_uid}] Upstream RCA ({up_repo}) for {issue['repo']}#{issue['number']} | رزومه بین الملل متن باز",
            "body": build_sub_issue_body(candidate, blueprint, master_url, up_repo),
            "labels": ["bug"],
        }
        if up_ms.get("number"):
            sub_payload["milestone"] = up_ms["number"]
        s_st, sub_res = gh_request("POST", f"repos/{ORG_NAME}/{up_repo}/issues", gh_token, sub_payload)
        if s_st in {200, 201}:
            gh_request("POST", f"repos/{ORG_NAME}/{HUB_REPO}/issues/{master_num}/sub_issues", gh_token, {"sub_issue_id": int(sub_res["id"])})
            sub_issues_created.append({"repo": up_repo, "number": int(sub_res["number"]), "url": sub_res["html_url"], "milestone": up_ms})

    ack_body = build_bilingual_ack_comment(candidate, blueprint, master_url, [s["url"] for s in sub_issues_created], repo_ms)
    c_st, c_res = gh_request("POST", f"repos/{ORG_NAME}/{issue['repo']}/issues/{issue['number']}/comments", gh_token, {"body": ack_body})
    record = {
        "rca_id": rca_id, "task_uid": task_uid,
        "source_issue": f"{ORG_NAME}/{issue['repo']}#{issue['number']}", "source_url": issue["url"],
        "severity": candidate["severity"], "sla_due_on": hub_ms["due_on"],
        "master_issue_number": master_num, "master_issue_url": master_url,
        "hub_milestone": hub_ms, "repo_milestone": repo_ms,
        "sub_issues": sub_issues_created,
        "ack_comment_url": c_res.get("html_url") if c_st in {200, 201} else None,
        "quarantine_state": "VERIFIED_ACTIVE" if is_verified_member else "STAGE_TRIAGE_QUARANTINED",
        "public_bugs_discussion_suppressed": not is_verified_member,
        "supersedes": candidate.get("supersedes") or [],
        "triaged_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    ledger.setdefault("records", {})[rca_id] = record
    return {"status": "ESCALATED", **record}
