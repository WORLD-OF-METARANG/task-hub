"""Bilingual Markdown & metadata renderers for GOV-RCA-12 Master/Sub-Issues and Ack Comments."""
from __future__ import annotations

import json
from typing import Any


def build_master_issue_body(
    candidate: dict[str, Any],
    blueprint: dict[str, Any],
    milestone: dict[str, Any],
) -> str:
    """Render bilingual Master RCA Issue body with METARANG-HUB-META & METARANG-RCA-ID marker."""
    issue = candidate["issue"]
    profile = issue.get("reporter_profile") or {}
    rca_id = candidate["rca_id"]
    task_uid = blueprint["task_uid"]
    meta = {
        "task_uid": task_uid,
        "epic_uid": "EP-INFRA-00",
        "target_repo": blueprint["reported_repo"],
        "shared_repos": ",".join(blueprint["execution_order_upstream_first"]),
        "fanout_mode": "MULTI_REPO" if len(blueprint["execution_order_upstream_first"]) > 1 else "SINGLE_REPO",
        "lockstep_group_uid": blueprint["lockstep_group_uid"],
        "severity": candidate["severity"],
        "sla_due": milestone["due_on"],
        "rca_id": rca_id,
    }
    supersedes_lines = "\n".join(f"- `Supersedes: {ref}`" for ref in (candidate.get("supersedes") or [])) or "- None"
    cs_lines = [
        f"- `{a['repo']}#{a['number']}` (`{a['path']}:{a['line']}`, `{a['rule_id']}`) -> **{a['verdict']}**: {a['note']}"
        for pack in (blueprint.get("code_scanning_evidence") or [])
        for a in (pack.get("alerts") or [])
    ]
    cs_block = "\n".join(cs_lines) or "- No matching open Code Scanning alerts surfaced via API."
    sym_lines = [
        f"- `{slug}`: {', '.join(f'`{s}`' for s in syms[:4])}"
        for slug, syms in (blueprint.get("code_graph_symbols") or {}).items()
        if syms
    ]
    sym_block = "\n".join(sym_lines) or "- No indexed code-graph symbols matched."
    stage_lines = "\n".join(f"1. **{g['milestone']}:** {g['requirement']}" for g in blueprint["stage_first_plan"])
    guard_lines = "\n".join(f"- {g}" for g in blueprint["non_regression_guardrails"])
    boundary = blueprint["boundary_decision"]

    return (
        f"<!-- METARANG-HUB-META {json.dumps(meta, ensure_ascii=False)} -->\n"
        f"<!-- METARANG-RCA-ID:{rca_id} -->\n\n"
        f"## Autonomous RCA Blueprint — `{task_uid}` (`GOV-RCA-12`)\n"
        f"- **Source Report:** {issue['url']} (`{issue['repo']}#{issue['number']}`)\n"
        f"- **Reporter:** `@{profile.get('github_login', issue['author'])}` (`{profile.get('citizen_id') or 'community'}` · {profile.get('role', 'Reporter')} · Priority: `{profile.get('reporter_priority', 'community')}`)\n"
        f"- **Severity & SLA Milestone:** `{candidate['severity']}` · Due `{milestone['due_on']}` (`{milestone['title']}`)\n"
        f"- **Triggers:** `{', '.join(candidate['triggers'])}`\n"
        f"- **Lockstep-Group-UID:** `{blueprint['lockstep_group_uid']}`\n"
        f"- **Upstream-Before-Downstream Execution Order:** `{' -> '.join(blueprint['execution_order_upstream_first'])}`\n"
        f"- **Repository Boundary Check (`RCA-INV-03`):** `{boundary['mode']}` (New repo via `IDEA-RFC` needed: `{boundary['new_repo_idea_rfc_needed']}`) — {boundary['rationale']}\n\n"
        f"### Historical Recurrence Linkage (`RCA-INV-02`)\n{supersedes_lines}\n\n"
        f"### Code-Graph Candidate Symbols\n{sym_block}\n\n"
        f"### Code Scanning Forensic Evidence\n{cs_block}\n\n"
        f"### Stage-First `GOV-STAGE-11` Milestone Gates (`RCA-INV-04`)\n"
        f"- **Dokploy Stage-Enabled Repos:** `{', '.join(blueprint['dokploy_stage_enabled_repos']) or 'none'}`\n{stage_lines}\n\n"
        f"### Non-Regression Guardrails\n{guard_lines}\n"
    )


def build_sub_issue_body(
    candidate: dict[str, Any],
    blueprint: dict[str, Any],
    master_url: str,
    up_repo: str,
) -> str:
    """Render concise upstream Sub-Issue body with LOCKSTEP & Stage-First binding."""
    issue = candidate["issue"]
    rca_id = candidate["rca_id"]
    supersedes_md = ", ".join(f"`{s}`" for s in (candidate.get("supersedes") or [])) or "None"
    return (
        f"<!-- METARANG-RCA-ID:{rca_id} -->\n"
        f"## Upstream RCA Sub-Issue (`{up_repo}`) — `{blueprint['task_uid']}`\n"
        f"- **Master Hub Task:** {master_url}\n"
        f"- **Downstream Reporter Issue:** {issue['url']} (`{issue['repo']}#{issue['number']}`)\n"
        f"- **Lockstep-Group-UID:** `{blueprint['lockstep_group_uid']}`\n"
        f"- **Execution Order:** `{' -> '.join(blueprint['execution_order_upstream_first'])}`\n"
        f"- **Supersedes:** {supersedes_md}\n"
        f"- **Stage-First Policy (`GOV-STAGE-11`):** Target `staging` first (`TH-05`) with mandatory regression test (`AUD-04`) and zero `CI-05` violations before Dokploy Stage + `k6` (`AUD-05`) and `main` promotion.\n"
    )


def build_bilingual_ack_comment(
    candidate: dict[str, Any],
    blueprint: dict[str, Any],
    master_url: str,
    sub_urls: list[str],
    milestone: dict[str, Any],
) -> str:
    """Render single polite bilingual triage acknowledgement with METARANG-RCA-ID marker."""
    rca_id = candidate["rca_id"]
    profile = candidate["issue"].get("reporter_profile") or {}
    login = profile.get("github_login") or candidate["issue"]["author"]
    cid = profile.get("citizen_id") or "Verified Reporter"
    sub_md = ", ".join(sub_urls) if sub_urls else "Linked directly under Master Task"
    supersedes_md = ", ".join(f"`{s}`" for s in (candidate.get("supersedes") or [])) or "—"

    return (
        f"<!-- METARANG-RCA-ID:{rca_id} -->\n"
        f"### 🔍 Autonomous RCA Triage & Milestone Scheduled (`GOV-RCA-12`)\n\n"
        f"<div dir=\"rtl\">\n\n"
        f"با سلام و سپاس از گزارش ارزشمند شما **@{login}** (`{cid}`)،\n\n"
        f"گزارش شما به‌صورت خودکار تحلیل و در صف رفع باگ **اولویت‌دار (`{candidate['severity']}`)** ثبت شد:\n"
        f"- **تسک مادر (`task-hub`):** {master_url}\n"
        f"- **زیر-ایشوهای مخازن درگیر (بالادست به پایین‌دست):** {sub_md}\n"
        f"- **مایلستون و موعد SLA (`due_on`):** `{milestone['title']}` — مهلت هدف: **`{milestone['due_on']}`**\n"
        f"- **پیوند سابقه تکراری (`Supersedes`):** {supersedes_md}\n"
        f"- **چرخه‌ی امن رفع باگ (`GOV-STAGE-11`):** ابتدا تست روی `staging` (`CI-05`) ← راستی‌آزمایی Dokploy Stage و `k6` (`AUD-05`) ← ارتقا به `main`.\n\n"
        f"این ایشو تا زمان استقرار نهایی روی `main` و تأیید رفع کامل **باز (OPEN)** باقی خواهد ماند.\n\n"
        f"</div>\n\n"
        f"---\n"
        f"**English Summary:** Thank you **@{login}** (`{cid}`). Your report has been triaged under **`{blueprint['task_uid']}`** "
        f"(Master Task: {master_url}, SLA Milestone: `{milestone['title']}` due `{milestone['due_on']}`, "
        f"Execution Order: `{' -> '.join(blueprint['execution_order_upstream_first'])}`). "
        f"Per **`GOV-STAGE-11`**, this issue remains **OPEN** until `staging` + Dokploy `k6` verification and `main` promotion complete.\n"
    )
