#!/usr/bin/env python3
"""BOT-1001 Governance-backed reply & Stage-QA promotion dossier renderer (<= 140 LOC)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from bot_1001_claim_verifier import render_matrix_md

TRUSTED_EVIDENCE_AUTHORS = {"github-actions[bot]", "world-of-metarang-governance-app[bot]"}
K6_RE = re.compile(r"<!--\s*METARANG-STAGE-K6-EVIDENCE\s+(\{.*?\})\s*-->", re.DOTALL)


def stage_qa_branch(task_uid: str, comment_id: str) -> str:
    return f"fix/{re.sub(r'[^a-z0-9]+', '-', task_uid.lower()).strip('-')}-stage-qa-{comment_id}"


def citations_md(packet: dict[str, Any]) -> str:
    topo, graph, audit, hub = (packet.get(k) or {} for k in ("topology", "code_graph", "audit_engine", "task_hub"))
    laws = ", ".join(f"`{l['law_id']}`" for l in packet.get("active_laws", []))
    cols = "; ".join(f"`{'` vs `'.join(c['files'])}` -> `{c['route']}`" for c in topo.get("file_collisions", [])) or "none"
    edges = topo.get("edges", {})
    return "\n".join([
        f"- `executive-specs` constitution `v{packet.get('constitution_version')}`: {laws}",
        f"- `repo-topology` (scanned `{topo.get('scanned_at')}`): file collisions: {cols}; upstream {edges.get('upstream')}; downstream {edges.get('downstream')}",
        f"- `code-graph` baseline `{str(graph.get('baseline_commit_sha'))[:12]}`: {graph.get('symbol_count')} symbols, {len(graph.get('app_router_files', []))} App Router files",
        f"- `audit-engine` technical-analysis `{audit.get('audit_version')}` (found={audit.get('found')})",
        f"- `task-hub` registry stage URL `{hub.get('stage_url')}`; missing sources: {packet.get('missing_sources') or 'none'}",
    ])


def latest_k6_evidence(comments: list[dict[str, Any]], head_sha: str) -> dict[str, Any] | None:
    """Newest trusted-bot METARANG-STAGE-K6-EVIDENCE payload for the given staging SHA."""
    found = None
    for c in sorted(comments, key=lambda c: (c.get("created_at", ""), c.get("id", 0))):
        if str((c.get("user") or {}).get("login", "")).lower() not in TRUSTED_EVIDENCE_AUTHORS:
            continue
        for m in K6_RE.finditer(str(c.get("body") or "")):
            try:
                ev = json.loads(m.group(1))
            except ValueError:
                continue
            if str(ev.get("staging_sha", "")).startswith(head_sha[:12]) or head_sha.startswith(str(ev.get("staging_sha", "x"))[:12]):
                found = {**ev, "_comment_url": c.get("html_url")}
    return found


def http_audit_md(report: dict[str, Any] | None, run_url: str = "") -> str:
    if not report:
        return "_No live Stage HTTP audit artifact supplied._"
    s = report.get("summary", {})
    return (f"Run: {run_url or 'n/a'} (runner `{report.get('runner')}`)\n\n"
            f"- probes: `{s.get('total')}`, failed: `{s.get('failed')}`, network errors: `{s.get('network_errors')}`\n"
            f"- redirect loops: `{s.get('redirect_loops')}`, multi-hop chains: `{s.get('multi_hop_chains')}`, 301/308 -> 404/5xx: `{s.get('redirect_to_404_5xx')}`\n"
            f"- assertions_passed: `{report.get('assertions_passed')}`")


def render_review_reply(comment_id: str, reviewer: str, packet: dict, results: list[dict], analysis: str, surface: str, branch: str) -> str:
    fixes = [r["claim_id"] for r in results if r["verdict"] == "VERIFIED_DEFECT_REMEDIATED" and r["defect_present_in_tree"]]
    plan = "" if not results else (f"Verified defects open in tree: {', '.join(fixes)}. Stage-QA delta branch: `{branch}` -> `staging`." if fixes and surface != "feature"
            else "No verified defect remains open in the inspected tree." if not fixes else "Verified defects will be fixed in this PR.")
    marker = f"<!-- METARANG-BOT-REVIEW-REPLY: {comment_id} -->" if comment_id != "0" else "<!-- METARANG-BOT-PROMOTION-DOSSIER -->"
    matrix = render_matrix_md(results) if results else "_No reviewer claims are in scope for this PR._"
    return (f"{marker}\n### 🤖 `metarang-bot-1001[bot]` Governance-Graph Verification for @{reviewer}\n\n"
            f"Surface: `{surface}`. Each claim was verified independently against the governance graph and the target source (no blind acceptance).\n\n"
            f"#### Governance-Graph citations\n{citations_md(packet)}\n\n#### Claim verification & feasibility matrix\n{matrix}\n\n{plan}\n"
            f"{chr(10) + analysis + chr(10) if analysis else ''}")


def render_promotion_dossier(base_reply: str, head_sha: str, k6: dict | None, http_md: str, evidence_run_url: str) -> str:
    k6_md = ("```json\n" + json.dumps({k: v for k, v in k6.items() if not k.startswith("_")}, sort_keys=True) + "\n```\n" + f"Official evidence comment: {k6.get('_comment_url')}"
             if k6 else f"**No trusted `METARANG-STAGE-K6-EVIDENCE` found for `{head_sha[:12]}`** — promotion stays blocked (`AUD-05`).")
    return (f"{base_reply}\n#### Stage HTTP audit (GitHub Actions runner)\n{http_md}\n\n#### AUD-05 k6 evidence for `{head_sha[:12]}`\n{k6_md}\n"
            f"{('Workflow run: ' + evidence_run_url) if evidence_run_url else ''}\n\n**HALT:** no merge to `main` (`AUTON-03`); human specialist `Approve` required.\n")


def load_json(path: str | None) -> dict | None:
    return json.loads(Path(path).read_text(encoding="utf-8")) if path and Path(path).is_file() else None
