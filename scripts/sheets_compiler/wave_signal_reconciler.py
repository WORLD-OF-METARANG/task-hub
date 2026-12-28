"""Canonical Signal Deduplicator, Tier-0 GOV-WAVE Top Partitioner & Specialist Wave Reconciler (<= 124 LOC)."""
from __future__ import annotations

import hashlib, json
from pathlib import Path
from typing import Any

from sheets_compiler.probabilistic_engine import classify_sci_branch


def _rj(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def is_dna_v210(dna: dict[str, Any]) -> bool:
    return (dna.get("dna_schema_version") or dna.get("schema_version") or "") == "2.1.0"


def compute_repo_topological_order(repos: list[str], edges_list: list[list[str]], consumer_graph: dict[str, list[str]]) -> dict[str, int]:
    rset = set(repos)
    out_e, in_d = {r: set() for r in repos}, {r: 0 for r in repos}
    cg_w = {r: len(consumer_graph.get(r) or []) for r in repos}
    raw_pairs: set[tuple[str, str]] = {(p, c) for p, cons in (consumer_graph or {}).items() for c in (cons or []) if p in rset and c in rset and p != c}
    for e in edges_list:
        if len(e) >= 2 and e[0] in rset and e[1] in rset and e[0] != e[1]:
            u, v = (e[0], e[1]) if str(e[2] if len(e) > 2 else "").startswith("lockstep_") else (e[1], e[0])
            if (v, u) not in raw_pairs: raw_pairs.add((u, v))
    for u, v in sorted(raw_pairs):
        out_e[u].add(v); in_d[v] += 1
    rem, order = set(repos), {}
    while rem:
        pick = min(rem, key=lambda r: (in_d[r], -cg_w[r], -len(out_e[r]), r))
        rem.remove(pick); order[pick] = len(order)
        for nb in out_e[pick] & rem: in_d[nb] = max(0, in_d[nb] - 1)
    return order


def _cluster_wave_pool(
    cands: list[str], prefix: str, peers: dict[str, set[str]], r_max: dict[str, float],
    topo: dict[str, int], by_r: dict[str, list[dict[str, Any]]], leases: dict[str, list[str]],
    rank_map: dict[str, int] | None = None, start_idx: int = 1,
) -> list[dict[str, Any]]:
    pool, waves = set(cands), []
    while pool:
        seed = next(r for r in cands if r in pool); pool.remove(seed)
        if rank_map is not None:
            rk = sorted(pool, key=lambda c: (abs(rank_map[c] - rank_map[seed]) // 4, -(1 if c in peers.get(seed, set()) else 0), rank_map[c], -r_max[c], c))
            chosen = sorted([seed] + rk[:(1 if len(pool) == 3 else min(2, len(rk)))], key=lambda r: (rank_map[r], topo.get(r, 999), -r_max[r], r))
        else:
            rk = sorted(pool, key=lambda c: (-(1 if c in peers.get(seed, set()) else 0), -(1 if classify_sci_branch(c) == classify_sci_branch(seed) else 0), -r_max[c], c))
            chosen = sorted([seed] + rk[:(1 if len(pool) == 3 else min(2, len(rk)))], key=lambda r: (topo.get(r, 999), -r_max[r], r))
        pool.difference_update(chosen)
        wi = [x for r in chosen for x in by_r[r]]
        uids = sorted({x["task_uid"] for x in wi if x.get("task_uid")} | {u for r in chosen for u in leases.get(r, [])})
        waves.append({"wave_id": f"{prefix}-{start_idx+len(waves):02d}", "tier": "TIER_0_GOVERNANCE" if rank_map is not None else "TIER_1_PRODUCT", "repos": chosen, "repo_count": len(chosen), "max_criticality_score": round(max(r_max[c] for c in chosen), 2), "open_findings_count": len(wi), "primary_sci_branch": classify_sci_branch(seed), "root_gap_summary": f"{len(wi)} open signals ({', '.join(chosen)})", "official_task_uids": uids[:8]})
    return waves


def reconcile_signals_and_waves(
    hub_root: Path, org_root: Path, reg_doc: dict[str, Any], signals: dict[str, Any],
    telemetry: dict[str, Any], tasks_doc: dict[str, Any], check_only: bool = False,
) -> dict[str, Any]:
    repos = [str(r["name"]) for r in (reg_doc.get("repositories") or []) if isinstance(r, dict) and r.get("name")]
    gov_cfg = _rj(hub_root / "schema/governance-control-plane.json")
    gov_ranks = {str(r["slug"]): int(r.get("layer_rank") or 99) for r in (gov_cfg.get("repositories") or []) if isinstance(r, dict) and r.get("slug")}
    root_sp, sheet_sp = hub_root / "ledger/live_governance_signals.json", hub_root / "ledger/sheets/live_governance_signals.json"
    persisted = _rj(root_sp) or _rj(sheet_sp)
    gov_audit = signals.get("governance_plane_audit") or persisted.get("governance_plane_audit") or {}
    if gov_audit: signals["governance_plane_audit"] = gov_audit
    sib = signals.setdefault("sibling_snapshot", {})
    if gov_ranks and all((org_root / r).is_dir() for r in gov_ranks):
        sib.setdefault("standardization_gaps", {})["dna_schema_lt_210_repos"] = [s for s in sorted(repos) if not is_dna_v210(_rj(org_root / s / "metarang.dna.json"))]
    raw_f = list(signals.get("open_findings") or []) + list(gov_audit.get("findings") or [])
    for inc in sorted((_rj(hub_root / "ledger/apps_script_health.json").get("open_incidents") or []), key=lambda x: str(x.get("incident_id") or "")):
        iid = str(inc.get("incident_id") or "").strip()
        if iid.startswith("GAS-ERR-"):
            raw_f.append({"finding_id": iid, "task_uid": "MR-GOV-SHEETS-WAVES-MERGE-01", "severity": str(inc.get("severity") or "HIGH"), "priority": "P1", "repo": hub_root.name, "domain": "devops", "status": "GAS_LOG_OPEN"})
    m_by_fid = {str(x["finding_id"]): x for x in (_rj(hub_root / "ledger/forensic-bug-manifest.json").get("issues") or []) if x.get("finding_id")}
    dedup: dict[str, dict[str, Any]] = {}
    for f in raw_f:
        fid = str(f.get("finding_id") or "").strip()
        if not fid or not f.get("repo"): continue
        m, prev_d = (m_by_fid.get(fid) or {}), dedup.get(fid, {})
        best_uid = str(m.get("task_uid") or (prev_d.get("task_uid") if str(prev_d.get("task_uid") or "").startswith("MR-BUG-") else "") or f.get("task_uid") or prev_d.get("task_uid") or "").strip()
        dedup[fid] = {**prev_d, **f, **({"repo": m.get("target_repo") or f["repo"], "severity": m.get("severity") or f.get("severity"), "priority": m.get("priority") or f.get("priority"), "domain": m.get("domain") or f.get("domain"), "issue_url": m.get("issue_url", "")} if m else {}), "task_uid": best_uid}
    scored = list(dedup.values())
    cg = (_rj(hub_root / "schema/repo-domain-metadata.json").get("cross_repo_consumer_arbiter") or {}).get("default_consumer_graph") or {}
    topo = compute_repo_topological_order(repos, sib.get("topology_edges") or [], cg) if any((org_root / r / "topology/edges.json").is_file() for r in gov_ranks) else (persisted.get("repo_topological_order") or compute_repo_topological_order(repos, sib.get("topology_edges") or [], cg))
    leases: dict[str, list[str]] = {}
    for t in tasks_doc.get("tasks") or []:
        uid, tr, st = str(t.get("task_uid") or "").strip(), str(t.get("target_repo") or "").strip(), str(t.get("stage") or "").lower()
        if uid and tr and st in ("in-progress", "review") and str(t.get("hub_status") or "").upper() != "COMPLETED" and (uid.startswith("MR-RCA-") or tr != hub_root.name):
            leases.setdefault(tr, []).append(uid)
    sev_score = {"CRITICAL": 64.0, "HIGH": 46.0, "MEDIUM": 32.0, "LOW": 22.0}
    lb_map = {(x["finding_id"], x["repo"]): x for x in (telemetry.get("critical_issues_leaderboard") or [])}
    peers: dict[str, set[str]] = {r: set() for r in repos}
    for e in sib.get("topology_edges") or []:
        if len(e) >= 2 and e[0] in peers and e[1] in peers and e[0] != e[1]:
            peers[e[0]].add(e[1]); peers[e[1]].add(e[0])
    by_r: dict[str, list[dict[str, Any]]] = {}
    for s in scored:
        lb = lb_map.get((s["finding_id"], s["repo"]))
        by_r.setdefault(s["repo"], []).append({**lb, "task_uid": str(s.get("task_uid") or lb.get("task_uid") or "").strip()} if lb else {"finding_id": s["finding_id"], "repo": s["repo"], "sci_branch": classify_sci_branch(s["repo"], s.get("domain", "")), "severity": s["severity"], "criticality_score": sev_score.get(str(s.get("severity") or "MEDIUM").upper(), 28.0), "task_uid": s["task_uid"]})
    r_max = {r: max(float(x["criticality_score"]) for x in items) for r, items in by_r.items()}
    gov_cands = sorted([r for r in r_max if r in gov_ranks], key=lambda r: (gov_ranks[r], topo.get(r, 999), -r_max[r], r))
    prod_cands = [r for r, _ in sorted(((r, sc) for r, sc in r_max.items() if r not in gov_ranks), key=lambda kv: (-kv[1], kv[0]))]
    dao_p = _rj(hub_root / "ledger/dao_prompt_votes.json").get("prompts") or {}
    g_idx = 1
    while f"GOV-WAVE-{g_idx:02d}" in dao_p and ((cr := (dao_p[f"GOV-WAVE-{g_idx:02d}"] or {}).get("coupled_repos")) and not (set(cr) & set(gov_cands)) or (g_idx == 1 and not cr and gov_cands and min(gov_ranks[r] for r in gov_cands) > 5)): g_idx += 1
    waves = _cluster_wave_pool(gov_cands, "GOV-WAVE", peers, r_max, topo, by_r, leases, rank_map=gov_ranks, start_idx=g_idx) + _cluster_wave_pool(prod_cands, "WAVE", peers, r_max, topo, by_r, leases)
    signals.update({"open_findings": scored, "total_open_signals_scored": len(scored), "repo_topological_order": topo})
    signals.setdefault("forensic_summary", {})["open_total"] = len(scored)
    signals["forensic_summary"]["open_by_severity"] = {sv: sum(1 for f in scored if f.get("severity") == sv) for sv in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    telemetry["coupled_remediation_waves"] = waves
    signals["signals_sha256"] = hashlib.sha256(json.dumps({k: v for k, v in signals.items() if k != "signals_sha256"}, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    if not check_only:
        for sp in (root_sp, sheet_sp):
            if _rj(sp).get("signals_sha256") != signals["signals_sha256"]:
                sp.parent.mkdir(parents=True, exist_ok=True); sp.write_text(json.dumps(signals, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return {"scored_signals": scored, "total_open_signals_scored": len(scored), "repo_topological_order": topo, "active_leases_by_repo": leases, "waves": waves, "by_repo": by_r, "repo_max_score": r_max}
