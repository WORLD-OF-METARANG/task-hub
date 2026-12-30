"""35-Column Canonical Issues_Queue Builder & Weighted XP Parameter Mapper (<= 120 LOC)."""
from __future__ import annotations

import json, re
from typing import Any

from sheets_compiler.operational_tabs import normalize_fleet_text

ORG_NAME = "WORLD-OF-METARANG"
_B_MAP = {"L1": 100, "L2": 250, "L3": 500, "L4": 1000}
_UI_DOMS = frozenset({"ui-ux", "nextjs", "react"})
_SEC_DOMS = frozenset({"blockchain", "devops"})

def _strip_org(ref: Any) -> str:
    txt = re.sub(r"^https?://github\.com/WORLD-OF-METARANG/", "", str(ref or "").strip(), flags=re.IGNORECASE)
    return re.sub(r"^WORLD-OF-METARANG/", "", txt, flags=re.IGNORECASE).strip("/")

def _norm_dom(raw_dom: str, sci: str, allowed: list[str]) -> str:
    cleaned = re.sub(r"^domain:", "", str(raw_dom or "").strip().lower())
    if cleaned in allowed:
        return cleaned
    br = str(sci or "").strip().lower()
    for needle, target in (("ui-ux", "ui-ux"), ("design", "ui-ux"), ("i18n", "ui-ux"), ("nextjs", "nextjs"), ("frontend", "nextjs"), ("react", "react"), ("golang", "golang"), ("backend", "golang"), ("laravel", "laravel"), ("3d-asset", "3d-assets"), ("unity", "unity"), ("spatial", "unity"), ("gis", "gis"), ("geo", "gis"), ("blockchain", "blockchain"), ("ai", "ai-mcp"), ("mcp", "ai-mcp")):
        if needle in br and target in allowed:
            return target
    return "devops"

def _derive_weights(tier: str, dom: str, base_score: int, shared_repos: str) -> tuple[int, float, float, float]:
    b_lvl = _B_MAP.get(str(tier or "L3").upper()[:2], 500)
    def_p = 0.1 if dom in _UI_DOMS else (0.4 if dom in _SEC_DOMS else 0.25)
    def_c = 0.3 if ("ALL-" in shared_repos or "," in shared_repos) else (0.15 if shared_repos else 0.0)
    best = (0.0, def_p, def_c, abs(round(b_lvl * (1.0 + def_p + def_c)) - base_score))
    for wt in (0.0, 0.2, 0.35):
        for wp in (0.1, 0.25, 0.4):
            for wc in (0.0, 0.15, 0.3):
                calc = round(b_lvl * (1.0 + wt + wp + wc))
                pen = abs(calc - base_score) + (0.01 if wp != def_p else 0.0) + (0.01 if wc != def_c else 0.0)
                if pen < best[3]:
                    best = (wt, wp, wc, pen)
    return b_lvl, best[0], best[1], best[2]

def _mk_35_row(uid: str, epic: str, dep: str, hub_st: str, disp_st: str, disp_at: str, slug: str, shared: str, dom: str, tier: str, base_sc: int, title: str, est_d: int, sla: str, assignee: str, cid: str, hub_url: str, tgt_url: str, sci: str, tpl_v: str, src: str, n_repos: int) -> list[Any]:
    b_lvl, wt, wp, wc = _derive_weights(tier, dom, base_sc, shared)
    t_clean = normalize_fleet_text(title, n_repos)
    if isinstance(t_clean, str) and t_clean.startswith(("+", "-", "@")):
        t_clean = f"'{t_clean}"
    fanout = "ORG_WIDE_ALL_REPOS" if "ALL-" in shared else ("MULTI_REPO_MIRROR" if shared else "SINGLE_TARGET_REPO")
    micro = json.dumps({"schema": "SoftwareSourceCode", "taskUid": uid, "repo": slug, "domain": dom, "tier": tier}, separators=(",", ":"))
    return [
        uid, epic, dep, f"docs/tasks/{uid}/README.md", hub_st, disp_st, disp_at,
        f"{ORG_NAME}/{slug}", normalize_fleet_text(shared, n_repos), dom, tier,
        "tech:modern" if wt >= 0.2 else "tech:aligned", b_lvl, wt, wp, wc, base_sc,
        f"{dom},{sci or 'governance'}", t_clean, micro, f"Canonical 35-col governed spec for {uid} on {ORG_NAME}/{slug}.",
        fanout, "1/1" if hub_st == "COMPLETED" else "0/1", "scripts/" if slug == "task-hub" else "src/",
        f"Governed {dom} boundary for {slug}", est_d, sla, assignee, cid, hub_url, tgt_url or hub_url,
        "", sci or f"{dom}-governance", tpl_v or "v2.3.0", src or "task-hub",
    ]

def build_issues_queue_35col_rows(
    tasks_doc: dict[str, Any], comp_doc: dict[str, Any], rca_doc: dict[str, Any], allowed_domains: list[str],
    n_repos: int = 0, forensic_doc: dict[str, Any] | None = None, dispatch_doc: dict[str, Any] | None = None,
) -> list[list[Any]]:
    comp_by_uid: dict[str, list[dict[str, Any]]] = {}
    for c in comp_doc.get("completions") or []:
        if u := str(c.get("task_uid") or "").strip().upper():
            comp_by_uid.setdefault(u, []).append(c)
    disp_map = (dispatch_doc or {}).get("dispatched") or {}
    seen: set[str] = set()
    rows: list[list[Any]] = []
    for t in tasks_doc.get("tasks") or []:
        uid = str(t.get("task_uid") or "").strip().upper()
        inum = int(t.get("issue_number") or 0)
        if not uid or (inum < 74 and not uid.startswith("MR-RCA-") and str(t.get("epic_uid") or "") != "EP-ALN-00" and uid != "EP-ALN-00"):
            continue
        seen.add(uid)
        comps = comp_by_uid.get(uid) or []
        done = str(t.get("stage") or "").lower() == "completed" or str(t.get("hub_status") or "").upper() == "COMPLETED" or bool(comps)
        slug = _strip_org(t.get("target_repo") or "task-hub") or "task-hub"
        dom = _norm_dom(str(t.get("domain") or ""), str(t.get("science_branch") or ""), allowed_domains)
        dep = ", ".join(t.get("depends_on") or []) if isinstance(t.get("depends_on"), list) else str(t.get("depends_on") or "")
        shared = f"ALL-{n_repos}-REPOS" if uid == "EP-ALN-00" and n_repos > 0 else str(t.get("shared_repos") or "")
        hub_url = str(t.get("issue_url") or (f"https://github.com/{ORG_NAME}/task-hub/issues/{inum}" if inum else ""))
        tgt_url = str((disp_map.get(uid) or {}).get("sub_issue_url") or t.get("target_issue_url") or hub_url)
        hub_st = "COMPLETED" if done else ("IN_HUB" if str(t.get("hub_status") or "").upper() in ("", "DRAFT") else str(t.get("hub_status")))
        disp_st = "COMPLETED" if done else "DISPATCHED_MIRRORED"
        rows.append(_mk_35_row(uid, str(t.get("epic_uid") or ""), dep, hub_st, disp_st, str(t.get("created_at") or t.get("dispatched_at") or t.get("updated_at") or (comps[0].get("completed_at") if comps else "") or "2026-12-22T00:00:00Z"), slug, shared, dom, str(t.get("tier") or "L4-architect"), int(t.get("base_score") or 1000), str(t.get("title") or f"[{uid}] Canonical Governance Alignment ({slug})"), int(t.get("estimated_days") or 3), str(t.get("sla_due") or ""), str(t.get("assignee_github") or (comps[0].get("github") if comps else "hosseinqadiri")), str(t.get("citizen_id") or (comps[0].get("citizen_id") if comps else "HM-2000001")), hub_url, tgt_url, str(t.get("science_branch") or ""), str(t.get("template_version") or "v2.3.0"), str(t.get("source") or "task-hub"), n_repos))
    for rec in (rca_doc.get("records") or {}).values():
        uid = str(rec.get("task_uid") or "").strip().upper()
        if not uid or uid in seen:
            continue
        seen.add(uid)
        slug = _strip_org(str(rec.get("source_issue") or "task-hub").split("#")[0]) or "task-hub"
        m_url = str(rec.get("master_issue_url") or "")
        rows.append(_mk_35_row(uid, "EP-INFRA-00", "", "IN_HUB", "DISPATCHED_MIRRORED", str(rec.get("created_at") or rec.get("updated_at") or "2026-12-22T00:00:00Z"), slug, "", "devops", "L3-advanced", 700, f"[{uid}] RCA Escalation ({rec.get('source_issue', '')})", 2, str(rec.get("sla_due_on") or ""), "hosseinqadiri", "HM-2000001", m_url, str(rec.get("source_issue_url") or m_url), "devops-cybersecurity", "v2.3.0", "rca-engine", n_repos))
    for bug in (forensic_doc or {}).get("issues") or []:
        fid, uid = str(bug.get("finding_id") or "").strip(), str(bug.get("task_uid") or "").strip().upper()
        if not uid or uid in seen or not fid.startswith(("GOV-PLANE-", "BUG-")):
            continue
        d_rec = disp_map.get(uid) or disp_map.get(str(bug.get("task_uid") or "")) or {}
        if str(d_rec.get("github_issue_state") or "").upper() == "CLOSED" or uid in comp_by_uid:
            continue
        seen.add(uid)
        slug = _strip_org(bug.get("target_repo") or bug.get("sub_repo") or "task-hub") or "task-hub"
        dom = _norm_dom(str(bug.get("domain") or "devops"), "", allowed_domains)
        i_url = str(bug.get("issue_url") or d_rec.get("sub_issue_url") or f"https://github.com/{ORG_NAME}/{slug}/issues")
        rows.append(_mk_35_row(uid, str(bug.get("epic_uid") or "EP-ORG-AUDIT-00"), "", "IN_HUB", "DISPATCHED_MIRRORED", str(d_rec.get("dispatched_at") or bug.get("created_at") or "2026-12-22T00:00:00Z"), slug, "", dom, str(bug.get("tier") or "L3-advanced"), int(bug.get("base_score") or 700), str(bug.get("title") or f"[BUG] [{uid}] {fid}"), 2, "", "hosseinqadiri", "HM-2000001", str(d_rec.get("hub_issue_url") or i_url), i_url, f"{dom}-governance", "v2.3.0", "forensic-bug-manifest", n_repos))
    return rows