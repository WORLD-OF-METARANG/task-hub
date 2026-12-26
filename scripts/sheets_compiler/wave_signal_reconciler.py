"""Canonical Signal Deduplicator, DNA 2.1.0 Reconciler & Topological Wave Partitioner (<= 105 LOC)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from sheets_compiler.probabilistic_engine import classify_sci_branch


def _rj(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def is_dna_v210(dna: dict[str, Any]) -> bool:
    return (dna.get("dna_schema_version") or dna.get("schema_version") or "") == "2.1.0"


def compute_repo_topological_order(
    repos: list[str], edges_list: list[list[str]], consumer_graph: dict[str, list[str]]
) -> dict[str, int]:
    rset = set(repos)
    out_e: dict[str, set[str]] = {r: set() for r in repos}
    in_d: dict[str, int] = {r: 0 for r in repos}
    cg_w = {r: len(consumer_graph.get(r) or []) for r in repos}
    raw_pairs: set[tuple[str, str]] = set()
    for prov, cons in (consumer_graph or {}).items():
        for c in cons or []:
            if prov in rset and c in rset and prov != c:
                raw_pairs.add((prov, c))
    for e in edges_list:
        if len(e) >= 2 and e[0] in rset and e[1] in rset and e[0] != e[1]:
            u, v = (e[0], e[1]) if str(e[2] if len(e) > 2 else "").startswith("lockstep_") else (e[1], e[0])
            if (v, u) not in raw_pairs:
                raw_pairs.add((u, v))
    for u, v in sorted(raw_pairs):
        out_e[u].add(v); in_d[v] += 1
    rem, order = set(repos), {}
    while rem:
        pick = min(rem, key=lambda r: (in_d[r], -cg_w[r], -len(out_e[r]), r))
        rem.remove(pick); order[pick] = len(order)
        for nb in out_e[pick] & rem:
            in_d[nb] = max(0, in_d[nb] - 1)
    return order


def reconcile_signals_and_waves(
    hub_root: Path, org_root: Path, reg_doc: dict[str, Any], signals: dict[str, Any],
    telemetry: dict[str, Any], tasks_doc: dict[str, Any], check_only: bool = False,
) -> dict[str, Any]:
    repos = [str(r["name"]) for r in (reg_doc.get("repositories") or []) if isinstance(r, dict) and r.get("name")]
    sib = signals.setdefault("sibling_snapshot", {})
    if all((org_root / r).is_dir() for r in ("repo-topology", "shared-contracts")):
        sib.setdefault("standardization_gaps", {})["dna_schema_lt_210_repos"] = [s for s in sorted(repos) if not is_dna_v210(_rj(org_root / s / "metarang.dna.json"))]
    raw_f = list(signals.get("open_findings") or [])
    for inc in sorted((_rj(hub_root / "ledger/apps_script_health.json").get("open_incidents") or []), key=lambda x: str(x.get("incident_id") or "")):
        iid = str(inc.get("incident_id") or "").strip()
        if iid.startswith("GAS-ERR-"):
            raw_f.append({"finding_id": iid, "task_uid": "MR-GOV-SHEETS-WAVES-MERGE-01", "severity": str(inc.get("severity") or "HIGH"), "priority": "P1", "repo": "task-hub", "domain": "devops", "status": "GAS_LOG_OPEN"})
    dedup = {(str(f.get("finding_id") or ""), str(f.get("repo") or "")): f for f in reversed(raw_f) if f.get("finding_id") and f.get("repo")}
    scored = list(reversed(list(dedup.values())))
    cg = (_rj(hub_root / "schema/repo-domain-metadata.json").get("cross_repo_consumer_arbiter") or {}).get("default_consumer_graph") or {}
    root_sp, sheet_sp = hub_root / "ledger/live_governance_signals.json", hub_root / "ledger/sheets/live_governance_signals.json"
    persisted = _rj(root_sp) or _rj(sheet_sp)
    topo = compute_repo_topological_order(repos, sib.get("topology_edges") or [], cg) if (org_root / "repo-topology/topology/edges.json").is_file() else (persisted.get("repo_topological_order") or compute_repo_topological_order(repos, sib.get("topology_edges") or [], cg))
    leases: dict[str, list[str]] = {}
    for t in tasks_doc.get("tasks") or []:
        uid, tr, st = str(t.get("task_uid") or "").strip(), str(t.get("target_repo") or "").strip(), str(t.get("stage") or "").lower()
        if uid and tr and st in ("in-progress", "review") and str(t.get("hub_status") or "").upper() != "COMPLETED" and (uid.startswith("MR-RCA-") or tr != "task-hub"):
            leases.setdefault(tr, []).append(uid)
    lb_map = {(x["finding_id"], x["repo"]): x for x in (telemetry.get("critical_issues_leaderboard") or [])}
    peers: dict[str, set[str]] = {r: set() for r in repos}
    for e in sib.get("topology_edges") or []:
        if len(e) >= 2 and e[0] in peers and e[1] in peers and e[0] != e[1]:
            peers[e[0]].add(e[1]); peers[e[1]].add(e[0])
    by_r: dict[str, list[dict[str, Any]]] = {}
    for s in scored:
        by_r.setdefault(s["repo"], []).append(lb_map.get((s["finding_id"], s["repo"])) or {"finding_id": s["finding_id"], "repo": s["repo"], "sci_branch": classify_sci_branch(s["repo"], s.get("domain", "")), "severity": s["severity"], "criticality_score": 28.0, "task_uid": s["task_uid"]})
    r_max = {r: max(float(x["criticality_score"]) for x in items) for r, items in by_r.items()}
    cands = [r for r, _ in sorted(r_max.items(), key=lambda kv: (-kv[1], kv[0]))]
    pool, waves = set(cands), []
    while pool:
        seed = next(r for r in cands if r in pool); pool.remove(seed)
        rk = sorted(pool, key=lambda c: (-(1 if c in peers.get(seed, set()) else 0), -(1 if classify_sci_branch(c) == classify_sci_branch(seed) else 0), -r_max[c], c))
        chosen = sorted([seed] + rk[:(1 if len(pool) == 3 else min(2, len(rk)))], key=lambda r: (topo.get(r, 999), -r_max[r], r))
        pool.difference_update(chosen)
        wi = [x for r in chosen for x in by_r[r]]
        uids = sorted({x["task_uid"] for x in wi if x.get("task_uid")} | {u for r in chosen for u in leases.get(r, [])})
        waves.append({"wave_id": f"WAVE-{len(waves)+1:02d}", "repos": chosen, "repo_count": len(chosen), "max_criticality_score": round(max(r_max[c] for c in chosen), 2), "open_findings_count": len(wi), "primary_sci_branch": classify_sci_branch(seed), "root_gap_summary": f"{len(wi)} open signals ({', '.join(chosen)})", "official_task_uids": uids[:8]})
    signals.update({"open_findings": scored, "total_open_signals_scored": len(scored), "repo_topological_order": topo})
    signals.setdefault("forensic_summary", {})["open_total"] = len(scored)
    telemetry["coupled_remediation_waves"] = waves
    signals["signals_sha256"] = hashlib.sha256(json.dumps({k: v for k, v in signals.items() if k != "signals_sha256"}, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    if not check_only:
        for sp in (root_sp, sheet_sp):
            if _rj(sp).get("signals_sha256") != signals["signals_sha256"]:
                sp.parent.mkdir(parents=True, exist_ok=True)
                sp.write_text(json.dumps(signals, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return {"scored_signals": scored, "total_open_signals_scored": len(scored), "repo_topological_order": topo, "active_leases_by_repo": leases, "waves": waves, "by_repo": by_r, "repo_max_score": r_max}
