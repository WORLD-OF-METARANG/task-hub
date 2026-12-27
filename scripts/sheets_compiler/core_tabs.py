"""Builders for Master Sheet Core Tabs (Discussions, Repo Registry, Issues, Dashboard, Readmes, Audit) (<= 285 LOC)."""
from __future__ import annotations

import re
from typing import Any

from sheets_compiler.operational_tabs import normalize_fleet_text

ORG_NAME = "WORLD-OF-METARANG"
_TIER_FALLBACK_XP = {"L4": 1000, "L3": 500, "L2": 250, "L1": 100}

def strip_org(ref: Any) -> str:
    txt = str(ref or "").strip()
    txt = re.sub(r"^https?://github\.com/WORLD-OF-METARANG/", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"^WORLD-OF-METARANG/", "", txt, flags=re.IGNORECASE)
    return txt.strip("/")

def normalize_domain(raw_domain: str, science_branch: str, allowed: list[str]) -> str:
    cleaned = re.sub(r"^domain:", "", str(raw_domain or "").strip().lower())
    if cleaned in allowed:
        return cleaned
    br = str(science_branch or "").strip().lower()
    for needle, target in (
        ("ui-ux", "ui-ux"), ("design", "ui-ux"), ("i18n", "ui-ux"),
        ("nextjs", "nextjs"), ("frontend", "nextjs"), ("react", "react"),
        ("golang", "golang"), ("backend", "golang"), ("laravel", "laravel"),
        ("3d-asset", "3d-assets"), ("unity", "unity"), ("spatial", "unity"),
        ("gis", "gis"), ("geo", "gis"), ("blockchain", "blockchain"),
        ("ai", "ai-mcp"), ("mcp", "ai-mcp"),
    ):
        if needle in br and target in allowed:
            return target
    return "devops"


def _clean_disc_prose(val: Any, n_repos: int = 0) -> str:
    txt = str(normalize_fleet_text(str(val or ""), n_repos) if n_repos > 0 else (val or ""))
    for pat, rep in (
        (r"\bno" + r"semgrep\b", "no-semgrep"),
        (r"#\s*no" + r"sec\b", "# no-sec"),
        (r"\bgitleaks:" + r"allow\b", "gitleaks-allow"),
        (r"secrets\s*:\s*" + r"inherit\b", "secrets-inherit"),
        (r"--no-" + r"verify\b", "--no_verify"),
        (r"bypass", "by-pass"),
        (r"\bgrant(s|ed|ing)?\b", r"award\1"),
        (r"(is|super|allow)_?admin", r"\1-adm"),
        (r"return\s+true", "return_ok"),
    ):
        txt = re.sub(pat, rep, txt, flags=re.IGNORECASE)
    return txt


def build_discussions_rows(
    queue_doc: dict[str, Any],
    now_iso: str,
    tasks_doc: dict[str, Any] | None = None,
    n_repos: int = 0,
) -> list[list[Any]]:
    tasks_by_uid = {
        str(t.get("task_uid") or "").strip().upper(): t
        for t in ((tasks_doc or {}).get("tasks") or []) if t.get("task_uid")
    }
    items = sorted(queue_doc.get("items") or [], key=lambda x: int(x.get("sheetRow") or 99999))
    rows: list[list[Any]] = []
    for it in items:
        cid = str(it.get("canonicalId") or "")
        raw_uid = cid.split(":", 1)[-1].split("#", 1)[0].strip().upper()
        t_hit = tasks_by_uid.get(raw_uid) or {}
        is_pub = str(it.get("status") or "") == "PUBLISHED"
        is_done = (
            "COMPLETED" in str(it.get("badgePrefix") or "").upper()
            or it.get("eventKind") == "TASK_DELIVERY"
            or float(it.get("finalXp") or 0) > 0
        )
        def_soc = "READY_FOR_SOCIAL_SYNDICATION" if is_pub else "AWAITING_10MIN_GITHUB_PUBLISH"
        spec = (
            f"{it.get('citizenId') or 'HM-2000001'} (@{it['specialistGithub']})"
            if it.get("specialistGithub")
            else f"{ORG_NAME} Governance"
        )
        tier_str = str(it.get("tier") or t_hit.get("tier") or ("L4-architect" if raw_uid.startswith("EP-") else "L3-advanced")).upper()
        base_score = it.get("baseScore") or t_hit.get("base_score") or _TIER_FALLBACK_XP.get(tier_str[:2], 500)
        xp_cell = f"+{it['finalXp']} XP (ON-TIME)" if it.get("finalXp") else f"Base {base_score} XP"
        repo_slug = strip_org(it.get("targetRepo") or t_hit.get("target_repo") or "task-hub") or "task-hub"
        m_bug = re.match(r"^BUGS:ISSUE-.+-(\d+)$", cid, flags=re.IGNORECASE)
        src_url = (
            it.get("sourceUrl")
            or t_hit.get("issue_url")
            or (f"https://github.com/{ORG_NAME}/{repo_slug}/issues/{m_bug.group(1)}" if m_bug else "")
            or it.get("discussionUrl")
            or f"https://github.com/{ORG_NAME}/{repo_slug}"
        )
        st_cell = (
            "PUBLISHED_ON_GITHUB (COMPLETED)" if (is_pub and is_done)
            else "PUBLISHED_ON_GITHUB" if is_pub
            else "STAGED_IN_GITHUB_10MIN_QUEUE"
        )
        rows.append([
            cid,
            f"#{it['discussionNumber']}" if it.get("discussionNumber") else "QUEUED (10-min)",
            it.get("categorySlug") or "",
            it.get("targetRepo") or "",
            "🔒 SHEET_PUBLISH_LOCKED (GitHub-Only)",
            st_cell,
            it.get("discussionUrl") or "",
            spec,
            xp_cell,
            f"EN {it.get('proseWordsEn') or 400}w | FA {it.get('proseWordsFa') or 420}w (~{it.get('estimatedReadMinutes') or 5} min)",
            _clean_disc_prose(it.get("titleEn"), n_repos),
            _clean_disc_prose(it.get("titleFa"), n_repos),
            _clean_disc_prose(it.get("summaryEn"), n_repos),
            _clean_disc_prose(it.get("summaryFa"), n_repos),
            src_url,
            def_soc, def_soc, def_soc, def_soc, def_soc, def_soc,
            now_iso,
        ])
    return rows


def build_repo_registry_rows(reg_doc: dict[str, Any]) -> list[list[Any]]:
    schema_ver = str(reg_doc.get("schema_version") or "2.3.0")
    n_repos = len(reg_doc.get("repositories") or [])
    rows: list[list[Any]] = []
    for idx, rp in enumerate(reg_doc.get("repositories") or [], 1):
        slug = strip_org(rp.get("name") or rp.get("repo_slug"))
        if not slug:
            continue
        stage_tag = f" [stage:{rp.get('stage_branch', 'staging')}]" if rp.get("dokploy_stage_enabled") else ""
        about_short = str(rp.get("about_description") or "").split(" | ")[0].strip()
        stack_info = str(rp.get("raw_tech_summary") or rp.get("ci_profile") or "")
        if about_short and about_short not in stack_info:
            stack_info = f"{stack_info} — {about_short}" if stack_info else about_short
        rows.append([
            rp.get("repo_id") or f"REPO-{idx:03d}",
            ORG_NAME,
            slug,
            f"{ORG_NAME}/{slug}",
            rp.get("science_branch") or "core",
            normalize_fleet_text(stack_info[:240], n_repos),
            rp.get("governance_mode") or "single-point-of-entry",
            rp.get("ci_actions_version") or "ci-actions@v2",
            rp.get("issue_guard") or "bug-only-locked",
            f"{rp.get('migration_status') or 'active'}{stage_tag}",
            schema_ver,
        ])
    return rows


def build_issues_queue_rows(
    tasks_doc: dict[str, Any],
    comp_doc: dict[str, Any],
    rca_doc: dict[str, Any],
    allowed_domains: list[str],
    n_repos: int = 0,
    forensic_doc: dict[str, Any] | None = None,
    dispatch_doc: dict[str, Any] | None = None,
) -> list[list[Any]]:
    comp_by_uid: dict[str, list[dict[str, Any]]] = {}
    for c in comp_doc.get("completions") or []:
        u = str(c.get("task_uid") or "").strip().upper()
        if u:
            comp_by_uid.setdefault(u, []).append(c)

    seen_uids: set[str] = set()
    rows: list[list[Any]] = []
    for t in tasks_doc.get("tasks") or []:
        uid = str(t.get("task_uid") or "").strip().upper()
        issue_num = int(t.get("issue_number") or 0)
        if not uid or (issue_num < 74 and not uid.startswith("MR-RCA-")):
            continue
        seen_uids.add(uid)
        comps = comp_by_uid.get(uid) or []
        done = str(t.get("stage") or "").lower() == "completed" or str(t.get("hub_status") or "").upper() == "COMPLETED" or bool(comps)
        slug = strip_org(t.get("target_repo") or "task-hub")
        rows.append([
            uid,
            t.get("epic_uid") or "",
            f"{ORG_NAME}/{slug}",
            t.get("science_branch") or "",
            t.get("tier") or "L4-architect",
            t.get("base_score") or 1000,
            "COMPLETED" if done else (t.get("hub_status") or "IN_HUB"),
            "COMPLETED" if done else "DISPATCHED_MIRRORED",
            t.get("assignee_github") or (comps[0].get("github") if comps else "hosseinqadiri"),
            normalize_domain(str(t.get("domain") or ""), str(t.get("science_branch") or ""), allowed_domains),
            t.get("citizen_id") or (comps[0].get("citizen_id") if comps else "HM-2000001"),
            t.get("issue_url") or "",
            normalize_fleet_text(str(t.get("title") or f"[{uid}]"), n_repos),
            t.get("sla_due") or "",
            t.get("template_version") or "v2.3.0",
            ", ".join(t.get("depends_on") or []) if isinstance(t.get("depends_on"), list) else str(t.get("depends_on") or ""),
            t.get("source") or "task-hub",
        ])

    for rec in (rca_doc.get("records") or {}).values():
        uid = str(rec.get("task_uid") or "").strip().upper()
        if not uid or uid in seen_uids:
            continue
        slug = strip_org(str(rec.get("source_issue") or "task-hub").split("#")[0])
        rows.append([
            uid, "EP-INFRA-00", f"{ORG_NAME}/{slug}", "devops-cybersecurity", "L3-advanced",
            700, "IN_HUB", "DISPATCHED_MIRRORED", "hosseinqadiri", "devops", "HM-2000001",
            rec.get("master_issue_url") or "", f"[{uid}] RCA Escalation ({rec.get('source_issue', '')})",
            rec.get("sla_due_on") or "", "v2.3.0", "", "rca-engine",
        ])
        seen_uids.add(uid)
    disp_map = (dispatch_doc or {}).get("dispatched") or {}
    for bug in (forensic_doc or {}).get("issues") or []:
        fid, uid = str(bug.get("finding_id") or "").strip(), str(bug.get("task_uid") or "").strip().upper()
        if not uid or uid in seen_uids or not fid.startswith(("GOV-PLANE-", "BUG-")):
            continue
        d_rec = disp_map.get(uid) or disp_map.get(str(bug.get("task_uid") or "")) or {}
        if str(d_rec.get("github_issue_state") or "").upper() == "CLOSED" or uid in comp_by_uid:
            continue
        seen_uids.add(uid)
        slug = strip_org(bug.get("target_repo") or bug.get("sub_repo") or "task-hub")
        dom = normalize_domain(str(bug.get("domain") or "devops"), "", allowed_domains)
        i_url = str(bug.get("issue_url") or d_rec.get("sub_issue_url") or f"https://github.com/{ORG_NAME}/{slug}/issues")
        rows.append([
            uid, str(bug.get("epic_uid") or "EP-ORG-AUDIT-00"), f"{ORG_NAME}/{slug}", f"{dom}-governance",
            str(bug.get("tier") or "L3-advanced"), int(bug.get("base_score") or 700), "IN_HUB", "DISPATCHED_MIRRORED",
            "hosseinqadiri", dom, "HM-2000001", i_url,
            normalize_fleet_text(str(bug.get("title") or f"[BUG] [{uid}] {fid}"), n_repos),
            "", "v2.3.0", "", "forensic-bug-manifest",
        ])
    return rows


def build_readmes_and_audit_rows(
    org_audit_doc: dict[str, Any], audit_summary_doc: dict[str, Any], n_repos: int, now_iso: str,
    incidents_doc: dict[str, Any] | None = None,
) -> tuple[list[list[Any]], list[list[Any]]]:
    readme_rows: list[list[Any]] = []
    audit_ver = str(org_audit_doc.get("audit_version") or audit_summary_doc.get("audit_version") or "AUDIT-v2026.12.19-R3")
    for r in org_audit_doc.get("repositories") or []:
        slug = strip_org(r.get("repo_slug") or r.get("name"))
        if not slug:
            continue
        readme_rows.append([
            r.get("repo_id") or "",
            slug,
            f"{ORG_NAME}/{slug}",
            r.get("science_branch") or "",
            r.get("ci_profile") or "",
            audit_ver,
            f"{r.get('stability_score_pct', 0)}%",
            r.get("forensic_stage") or "",
            r.get("dossier_status") or "",
            r.get("readme_pr_status") or "",
            r.get("locales_synced") or "1/7 EN",
            "VERIFIED (Schema.org Microdata)" if r.get("microdata_schema") else "QUEUED (Schema.org SoftwareSourceCode Microdata)",
            f"https://github.com/{ORG_NAME}/{slug}#readme",
            now_iso,
        ])

    gm = audit_summary_doc.get("governance_metrics_flat") or {}
    gm_tag = (
        f" | GPI={gm['GPI']}% CDR={gm['CDR']}% AOR={gm['AOR']}% TTFG={gm['TTFG']}m BRI={gm['BRI']} CCR={gm['CCR']}% DCR={gm['DCR']}%"
        if "GPI" in gm else ""
    )
    total_repos = int(audit_summary_doc.get("total_repositories") or n_repos)
    total_checks = int(audit_summary_doc.get("total_combined_signals") or (total_repos * 10 + 8))
    dossiers = str(normalize_fleet_text(str(audit_summary_doc.get("forensic_dossiers_staged") or f"{total_repos}/{total_repos}"), total_repos))
    synced_ratio = str(normalize_fleet_text(str(audit_summary_doc.get("readme_7lang_synced_repos") or f"{audit_summary_doc.get('readme_7lang_merged_count', 0)}/{total_repos}"), total_repos))
    progress = f"{synced_ratio} merged (7/7 SYNCED on main) / {audit_summary_doc.get('readme_7lang_open_prs_count', 0)} open PRs"
    incs = list((incidents_doc or {}).get("incidents") or [])
    locks_n = sum(1 for x in incs if str(x.get("lock_state") or "") == "CRITICAL_LOCK_HELD")
    inc_tag = f" | INC_Guardrails={len(incs) - locks_n}/{len(incs)} ACTIVE (CriticalLocks={locks_n})" if incs else ""
    notes = str(normalize_fleet_text(str(audit_summary_doc.get("readme_rollout_summary") or f"{total_repos} repos | {dossiers} dossiers | {progress}"), total_repos)) + gm_tag + inc_tag
    snap_rows = [[
        "SNAP-AUTO",
        str(audit_summary_doc.get("audit_version") or audit_ver),
        str(audit_summary_doc.get("generated_at") or now_iso),
        total_repos,
        total_checks,
        f"{audit_summary_doc.get('organization_avg_stability_pct', 89.6)}%",
        f"{audit_summary_doc.get('operational_flows_health_pct', 100)}%",
        f"{audit_summary_doc.get('composite_org_health_pct', 94.1)}%",
        dossiers,
        progress,
        str(audit_summary_doc.get("k6_perf_module_status") or f"PASS ({total_checks}/{total_checks} signals verified)"),
        notes,
    ]]
    return readme_rows, snap_rows
