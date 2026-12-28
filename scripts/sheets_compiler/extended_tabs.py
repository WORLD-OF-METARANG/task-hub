"""Builders for Master Sheet Tabs 10..13 (Contributors, Forensic Bugs, Historical Tasks, Core Algorithms) (<= 285 LOC)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
from typing import Any

from .core_tabs import strip_org
from .operational_tabs import normalize_fleet_text

_CLOSED_DISPATCH_STATES = frozenset({"SKIPPED_ALREADY_CLOSED", "COMPLETED", "CLOSED_ON_GITHUB", "SELF_REMEDIATED", "REMEDIATED_BY_PEER"})


def build_contributors_rows(contrib_doc: dict[str, Any], now_iso: str) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for r in contrib_doc.get("rows") or []:
        rows.append([
            int(r.get("rank") or 0),
            str(r.get("profile_id_or_login") or ""),
            str(r.get("citizen_id_status") or ""),
            str(r.get("github_login") or ""),
            str(r.get("career_tier") or ""),
            int(r.get("repos_contributed_count") or 0),
            int(r.get("live_tasks_count") or 0),
            int(r.get("live_prs_count") or 0),
            int(r.get("historical_tasks_count") or 0),
            str(r.get("kpi_type") or "Hist-KPI"),
            round(float(r.get("kpi_score_100") or 0.0), 1),
            float(r.get("live_xp") or 0),
            float(r.get("historical_verified_xp") or 0),
            float(r.get("supervisor_arbiter_xp") or 0),
            float(r.get("active_penalties_xp") or 0),
            str(r.get("appeal_status") or "CLEAN_RECORD"),
            float(r.get("net_total_xp") or 0),
            str(r.get("profile_github_url") or ""),
            str(r.get("updated_at_utc") or now_iso),
        ])
    return rows


def _collect_completed_uids(
    comp_doc: dict[str, Any] | None,
    tasks_doc: dict[str, Any] | None,
) -> set[str]:
    done: set[str] = set()
    for c in (comp_doc or {}).get("completions") or []:
        u = str(c.get("task_uid") or "").strip().upper()
        if u:
            done.add(u)
    for t in (tasks_doc or {}).get("tasks") or []:
        u = str(t.get("task_uid") or "").strip().upper()
        if u and (
            str(t.get("stage") or "").lower() == "completed"
            or str(t.get("hub_status") or "").upper() == "COMPLETED"
        ):
            done.add(u)
    return done


def build_forensic_bugs_rows(
    forensic_doc: dict[str, Any], dispatch_doc: dict[str, Any], accountability_doc: dict[str, Any],
    rca_doc: dict[str, Any], dossier_index: dict[str, Any], comp_doc: dict[str, Any] | None = None,
    tasks_doc: dict[str, Any] | None = None, incidents_doc: dict[str, Any] | None = None,
) -> list[list[Any]]:
    dispatched = dispatch_doc.get("dispatched") or {}
    dossier_repos = dossier_index.get("repositories") or {}
    completed_uids = _collect_completed_uids(comp_doc, tasks_doc)

    acc_by_inc: dict[str, dict[str, Any]] = {}
    acc_by_uid: dict[str, dict[str, Any]] = {}
    for rec in accountability_doc.get("records") or []:
        inc = str(rec.get("incident_id") or "").strip().upper()
        uid = str(rec.get("task_uid") or "").strip().upper()
        if inc:
            acc_by_inc[inc] = rec
        if uid:
            acc_by_uid[uid] = rec

    rca_by_repo: dict[str, str] = {}
    for rca in (rca_doc.get("records") or {}).values():
        src = strip_org(str(rca.get("source_issue") or "").split("#")[0]).lower()
        link = f"[{rca.get('task_uid', '')}] {rca.get('master_issue_url', '')}".strip()
        if src and link:
            rca_by_repo[src] = link

    rows: list[list[Any]] = []
    for it in forensic_doc.get("issues") or []:
        fid = str(it.get("finding_id") or "").strip()
        uid = str(it.get("task_uid") or "").strip()
        uid_up = uid.upper()
        repo = strip_org(it.get("sub_repo") or it.get("target_repo") or "")
        disp = dispatched.get(uid) or {}
        inc_ids = [str(x).upper() for x in (it.get("incident_ids") or [])]
        acc = acc_by_uid.get(uid_up) or next((acc_by_inc[i] for i in inc_ids if i in acc_by_inc), None)

        raw_disp_status = str(disp.get("status") or "STAGED_FOR_REMEDIATION").strip().upper()
        gh_issue_closed = str(disp.get("github_issue_state") or "").strip().upper() == "CLOSED"
        acc_rem = str((acc or {}).get("remediation_status") or "").strip().upper()

        if acc_rem == "SELF_REMEDIATED":
            self_rem = "75% Self-Remediated"
            status = "SELF_REMEDIATED"
        elif acc_rem == "REMEDIATED_BY_PEER":
            self_rem = "Remediated By Peer (0% Forgiveness)"
            status = "REMEDIATED_BY_PEER"
        elif raw_disp_status == "SKIPPED_ALREADY_CLOSED":
            self_rem = "Closed / Verified"
            status = "SKIPPED_ALREADY_CLOSED"
        elif uid_up in completed_uids or gh_issue_closed or raw_disp_status in _CLOSED_DISPATCH_STATES:
            self_rem = "Closed / Verified"
            status = "COMPLETED"
        else:
            self_rem = "Eligible (75% Self-Remediated on Verified Fix)"
            status = raw_disp_status or "STAGED_FOR_REMEDIATION"

        d_entry = dossier_repos.get(repo) or {}
        dossier_url = str(
            d_entry.get("dossier_url")
            or "https://github.com/WORLD-OF-METARANG/audit-engine/blob/main/catalog/dossier-url-index.json"
        )
        rows.append([fid, uid, str(it.get("severity") or "MEDIUM"), str(it.get("priority") or "P2"), repo, str(it.get("domain") or "devops"), str(it.get("tier") or "L3-advanced"), status, self_rem, str(it.get("attributed_author") or "Unassigned"), str(it.get("author_xp_penalty_label") or "0 XP"), rca_by_repo.get(repo.lower(), ""), dossier_url, str(it.get("location") or "")[:200]])
    if incidents_doc:
        rows.extend(build_incident_lesson_rows(incidents_doc))
    return rows


def build_incident_lesson_rows(incidents_doc: dict[str, Any] | None) -> list[list[Any]]:
    inc_url = "https://github.com/WORLD-OF-METARANG/task-hub/blob/main/ledger/forensic-incident-lessons.json"
    out: list[list[Any]] = []
    for inc in (incidents_doc or {}).get("incidents") or []:
        if not (iid := str(inc.get("incident_id") or "").strip()):
            continue
        sev = str(inc.get("severity") or "HIGH").strip().upper()
        st = "STAGED_CRITICAL_LOCK" if str(inc.get("lock_state") or "") == "CRITICAL_LOCK_HELD" else "SELF_REMEDIATED"
        loc = f"[HALTED-LOCK LESSON] {inc.get('title', '')} | GUARDRAIL: {inc.get('guardrail', '')}"[:200]
        out.append([iid, str(inc.get("task_uid") or (incidents_doc or {}).get("task_uid") or "MR-GOV-WORKBOOK-16TAB-FULL-DYNAMIC-01"), sev, {"CRITICAL": "P0", "HIGH": "P1"}.get(sev, "P2"), "task-hub", "devops", "L4-architect", st, "75% Self-Remediated", "hosseinqadiri", "0 XP (Governance Guardrail)", "", inc_url, loc])
    return out


def build_historical_tasks_rows(hist_doc: dict[str, Any]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    prev_by_repo: dict[str, str] = {}
    for t in hist_doc.get("tasks") or []:
        ht_uid = str(t.get("historical_task_uid") or "")
        repo = strip_org(t.get("repo_slug") or "")
        contribs = t.get("contributors") or []
        author_parts: list[str] = []
        for c in contribs[:5]:
            if isinstance(c, dict):
                who = c.get("github") or c.get("github_login") or c.get("profile_id") or c.get("author") or "hosseinqadiri"
                share = c.get("share_pct") or c.get("proportion_pct")
                xp = c.get("awarded_xp") or c.get("xp")
                if share is not None:
                    author_parts.append(f"{who} ({share}%)")
                elif xp is not None:
                    author_parts.append(f"{who} ({xp} XP)")
                else:
                    author_parts.append(str(who))
            else:
                author_parts.append(str(c))
        raw_anchor = str(t.get("evolution_ready_anchor") or "").strip()
        if not raw_anchor or raw_anchor == f"Evolves-From: {ht_uid}" or raw_anchor.endswith(f": {ht_uid}"):
            anchor = f"Evolves-From: {prev_by_repo[repo]}" if repo in prev_by_repo else "GENESIS_ROOT"
        else:
            anchor = raw_anchor
        if repo and ht_uid:
            prev_by_repo[repo] = ht_uid
        rows.append([
            ht_uid,
            repo,
            str(t.get("science_branch") or ""),
            str(t.get("capability_domain") or ""),
            str(t.get("feature_module") or ""),
            str(t.get("tier") or ""),
            str(t.get("delivery_type") or ""),
            str(normalize_fleet_text(str(t.get("title_en") or "")[:180], 0)),
            str(normalize_fleet_text(str(t.get("title_fa") or "")[:180], 0)),
            "; ".join(author_parts),
            float(t.get("effective_pool_xp") or 0),
            anchor,
            str(t.get("completed_at_utc") or ""),
        ])
    return rows


def _locate_live_symbol_span(source_text: str, symbol_anchor: str) -> tuple[int, int] | None:
    lines = source_text.splitlines()
    if not lines or not symbol_anchor:
        return None
    decl_pat = re.compile(
        rf"^\s*(?:export\s+)?(?:async\s+)?(?:public\s+|private\s+|protected\s+|internal\s+)?(?:function|def|func|class|contract|struct|const|let|var)\b.*\b{re.escape(symbol_anchor)}\b"
    )
    anchor_idx = next((i for i, ln in enumerate(lines) if decl_pat.search(ln)), -1)
    if anchor_idx < 0:
        anchor_idx = next((i for i, ln in enumerate(lines) if symbol_anchor in ln), -1)
    if anchor_idx < 0:
        return None
    start_line, first_line, total = anchor_idx + 1, lines[anchor_idx], len(lines)
    if re.match(r"^\s*(?:async\s+)?(?:def|class)\s+", first_line):
        base_indent = len(first_line) - len(first_line.lstrip(" "))
        end_idx = anchor_idx
        for j in range(anchor_idx + 1, min(total, anchor_idx + 250)):
            s = lines[j].strip()
            if not s:
                continue
            if (len(lines[j]) - len(lines[j].lstrip(" "))) <= base_indent and not s.startswith(("#", ")", "]", "}")):
                break
            end_idx = j
        return start_line, max(start_line, end_idx + 1)
    depth, seen, end_idx = 0, False, anchor_idx
    for j in range(anchor_idx, min(total, anchor_idx + 250)):
        opens, closes = lines[j].count("{"), lines[j].count("}")
        seen = seen or (opens > 0)
        depth += opens - closes
        end_idx = j
        if seen and depth <= 0:
            break
    if not seen:
        end_idx = min(total - 1, anchor_idx + 35)
    return start_line, max(start_line, end_idx + 1)


def build_core_algorithms_rows(algo_doc: dict[str, Any], org_root: Path | None = None) -> list[list[Any]]:
    spec_anchors: dict[str, str] = {}
    cg_ts = ""
    if org_root and (org_root / "core-algorithms/.git").exists():
        raw_ts = subprocess.run(["git", "-C", str(org_root / "core-algorithms"), "log", "-1", "--format=%cI", "--", "catalog/algorithms-registry.json"], capture_output=True, text=True, check=False, timeout=4).stdout.strip()
        if raw_ts:
            cg_ts = datetime.fromisoformat(raw_ts).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if org_root and (org_root / "core-algorithms/scripts/algorithm_specs.json").is_file():
        sdoc = json.loads((org_root / "core-algorithms/scripts/algorithm_specs.json").read_text(encoding="utf-8"))
        spec_anchors = {str(s["algo_id"]): str(s.get("symbol_anchor") or "") for s in (sdoc.get("algorithms") or []) if s.get("algo_id")}
    rows: list[list[Any]] = []
    for a in algo_doc.get("algorithms") or []:
        aid = str(a.get("algo_id") or "")
        repo = strip_org(a.get("source_repo") or "")
        perm = str(a.get("permalink") or "")
        rel_fp = str(a.get("file_path") or "")
        if org_root and repo and rel_fp and (org_root / repo / rel_fp).is_file() and "#L" in perm:
            anchor = spec_anchors.get(aid) or str(a.get("symbol_name") or "").split("(")[0].split(".")[-1].strip()
            span = _locate_live_symbol_span((org_root / repo / rel_fp).read_text(encoding="utf-8", errors="ignore"), anchor)
            if span:
                perm = re.sub(r"#L\d+(?:-L\d+)?$", f"#L{span[0]}-L{span[1]}", perm)
        rows.append([
            aid,
            str(a.get("category") or ""),
            repo,
            str(a.get("title_en") or ""),
            str(a.get("symbol_name") or ""),
            "LOCKED" if a.get("invariant_locked") else "TRACKED",
            str(a.get("time_complexity") or "O(N)"),
            str(a.get("space_complexity") or "O(N)"),
            str(a.get("test_coverage_status") or "unknown"),
            perm,
            str(a.get("sha256_ast_fingerprint") or ""),
            str(cg_ts or a.get("verified_at_utc") or ""),
        ])
    return rows
