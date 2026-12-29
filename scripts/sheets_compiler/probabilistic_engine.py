"""Deterministic TELEMETRY_SCHEMA_V3 Probabilistic Engine & 2-3 Repo Wave Clusterer (AE-MOD-01 <= 135 LOC)."""
from __future__ import annotations

import math
import random
from typing import Any

FIXED_SEED = 20261226
SCI_BRANCHES: list[tuple[str, str]] = [
    ("SCI-01", "Agentic AI & Multi-Agent Arbitration"), ("SCI-02", "Formal Languages, MFL Compiler & Code Graph"),
    ("SCI-03", "Cryptoeconomics, DeFi & DAO Governance"), ("SCI-04", "Spatial Computing, 3D Geometry & Autonomous GIS"),
    ("SCI-05", "High-Throughput Distributed Systems & Sovereign SSO"), ("SCI-06", "Zero-Override Cybersecurity & HTTP/3 Control-Plane"),
    ("SCI-07", "HCI, Design Systems & 7-Language i18n"), ("SCI-08", "Computational Governance, Graph Topology & Ledger Ops"),
]
_REPO_SCI = {
    "ai-mcp-server": "SCI-01", "ai-npc-engine": "SCI-01", "metarang-media": "SCI-01", "multiverse-foundation": "SCI-02", "code-graph": "SCI-02", "core-algorithms": "SCI-02", "shared-contracts": "SCI-02",
    "shared-sdk": "SCI-02", "token-psc": "SCI-03", "token-psd": "SCI-03", "defi-uniswap-liquidity": "SCI-03", "dao-governance": "SCI-03", "contracts-citizen-levels": "SCI-03", "contracts-sovereign-assets": "SCI-03",
    "blockchain-abi": "SCI-03", "world-3d-client": "SCI-04", "world-3d-server": "SCI-04", "assets-3d-models": "SCI-04", "geo-maps": "SCI-04", "map-api": "SCI-04", "map-web": "SCI-04", "shop-3d-api": "SCI-04",
    "shop-3d-web": "SCI-04", "core-microservices": "SCI-05", "sso-core": "SCI-05", "faqhub-api": "SCI-05", "admin-panel": "SCI-05", "github-bale-router": "SCI-05", "security-http3-api": "SCI-06", "ci-actions": "SCI-06",
    "audit-engine": "SCI-06", "ui-ux": "SCI-07", "i18n-engine": "SCI-07", "web-nextjs": "SCI-07", "app-reactjs": "SCI-07", "sso-web": "SCI-07", "faqhub-web": "SCI-07", "task-hub": "SCI-08", "repo-topology": "SCI-08", "executive-specs": "SCI-08", ".github": "SCI-08",
}
_SEV_W = {"CRITICAL": 100.0, "HIGH": 80.0, "MEDIUM": 48.0, "LOW": 22.0}


def classify_sci_branch(slug: str, hint: str = "") -> str:
    if slug in _REPO_SCI:
        return _REPO_SCI[slug]
    h = f"{slug} {hint}".lower()
    return next((c for kw, c in (("mcp", "SCI-01"), ("ai", "SCI-01"), ("compiler", "SCI-02"), ("graph", "SCI-02"), ("token", "SCI-03"), ("dao", "SCI-03"), ("blockchain", "SCI-03"), ("3d", "SCI-04"), ("gis", "SCI-04"), ("backend", "SCI-05"), ("sso", "SCI-05"), ("security", "SCI-06"), ("ui-ux", "SCI-07"), ("frontend", "SCI-07"), ("i18n", "SCI-07")) if kw in h), "SCI-08")


def _inv4(m: list[list[float]]) -> list[list[float]]:
    aug = [r[:] + [1.0 if i == j else 0.0 for j in range(4)] for i, r in enumerate(m)]
    for col in range(4):
        piv = max(range(col, 4), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        aug[col] = [v / (aug[col][col] or 1e-9) for v in aug[col]]
        for r in (x for x in range(4) if x != col):
            aug[r] = [aug[r][c] - aug[r][col] * aug[col][c] for c in range(8)]
    return [r[4:] for r in aug]


def run_probabilistic_telemetry(
    signals: dict[str, Any], reg_doc: dict[str, Any], tasks_doc: dict[str, Any], comp_doc: dict[str, Any],
    org_audit_doc: dict[str, Any], audit_summary_doc: dict[str, Any], algo_rows: list[list[Any]], hist_rows: list[list[Any]],
) -> dict[str, Any]:
    rng = random.Random(FIXED_SEED)
    repos = [str(r["name"]) for r in (reg_doc.get("repositories") or []) if isinstance(r, dict) and r.get("name")]
    n_repos = max(1, len(repos))
    stab = {str(r.get("repo_slug") or r.get("name")): float(r.get("stability_score_pct") or 88.0) for r in (org_audit_doc.get("repositories") or [])}
    reg_uids = {str(t.get("task_uid") or "").strip().upper(): str(t.get("task_uid") or "").strip() for t in (tasks_doc.get("tasks") or []) if t.get("task_uid")}
    sib = signals.get("sibling_snapshot") or {}
    anc, desc, peers = {r: [] for r in repos}, {r: set() for r in repos}, {r: {} for r in repos}
    for s, t, rel in (sib.get("topology_edges") or []):
        rho = 0.85 if ("lockstep" in rel or "contract" in rel) else 0.55
        if t in anc and s != t:
            anc[t].append((s, rho))
        if s in desc and s != t:
            desc[s].add(t)
        if s in peers and t in peers and s != t:
            peers[s][t] = peers[t][s] = max(peers[s].get(t, 0.0), rho)

    open_f, lock_r = list(signals.get("open_findings") or []), {x["repo"] for x in (sib.get("lockfile_advisories") or [])}
    abi_p, std_g = (sib.get("contract_abi_parity") or {}), (sib.get("standardization_gaps") or {})
    by_r: dict[str, list[dict[str, Any]]] = {r: [] for r in repos}
    for f in open_f:
        by_r.setdefault(f["repo"], []).append(f)

    p_def = {r: min(0.85, round(0.04 * len(by_r.get(r, [])) + (0.18 if r in lock_r else 0.0) + (0.20 if r in ("shared-sdk", "blockchain-abi") else 0.0), 4)) for r in repos}
    p_casc = {r: round(1.0 - math.prod(1.0 - p_def.get(u, 0.05) * rho for u, rho in anc.get(r, [])), 4) for r in repos}
    bri = {r: round(min(100.0, 22.0 + (len(desc.get(r, set())) / n_repos) * 180.0 + len(peers.get(r, {})) * 5.0), 2) for r in repos}

    q_m, r_m = [[0.18, 0.62, 0.0, 0.0], [0.0, 0.15, 0.72, 0.0], [0.0, 0.05, 0.22, 0.58], [0.0, 0.0, 0.10, 0.14]], [[0.16, 0.04], [0.10, 0.03], [0.11, 0.04], [0.73, 0.03]]
    n_m = _inv4([[1.0 - q_m[i][j] if i == j else -q_m[i][j] for j in range(4)] for i in range(4)])
    markov = [[st, round(sum(n_m[i]), 4), round(sum(n_m[i][k] * r_m[k][0] for k in range(4)), 4), round(1.0 - sum(n_m[i][k] * r_m[k][0] for k in range(4)), 4), max(1, int(round(sum(n_m[i]) * 4))), round(sum(n_m[i]) * 5.5, 2), round((1.0 - sum(n_m[i][k] * r_m[k][0] for k in range(4))) * 100.0, 2)] for i, st in enumerate(("BACKLOG", "SCHEDULED", "IN_PROGRESS", "ARBITRATION_REVIEW"))]

    leases, direct_pr = set((signals.get("sla_and_leases") or {}).get("th04_active_lease_repos") or []), set(std_g.get("direct_main_pr_template_sync_repos") or [])
    lb = []
    for f in open_f:
        rp = f["repo"]
        sev_s = min(100.0, _SEV_W.get(f["severity"], 48.0) + (12.0 if rp in lock_r or rp in ("shared-sdk", "blockchain-abi") else 0.0))
        bri_s = min(100.0, 0.55 * bri.get(rp, 25.0) + 0.45 * (p_casc.get(rp, 0.1) * 100.0))
        sla_s = 68.0 if rp in leases else (56.0 if f["severity"] == "CRITICAL" else 38.0)
        hlth_s = min(100.0, (100.0 - stab.get(rp, 88.0)) * 3.5 + (25.0 if rp in direct_pr or rp in lock_r else 12.0))
        uid = reg_uids.get(str(f["task_uid"]).upper(), str(f["task_uid"]) if str(f["task_uid"]).startswith("MR-FIX-") else "REGISTRATION_REQUIRED_VIA_TASK_HUB")
        lb.append({"finding_id": f["finding_id"], "repo": rp, "sci_branch": classify_sci_branch(rp, f["domain"]), "severity": f["severity"], "criticality_score": round(min(100.0, 0.35 * sev_s + 0.30 * bri_s + 0.20 * sla_s + 0.15 * hlth_s), 2), "task_uid": uid})
    lb.sort(key=lambda x: (-x["criticality_score"], x["repo"], x["finding_id"]))
    for i, it in enumerate(lb, 1):
        it["rank"] = i

    r_max = {r: max((x["criticality_score"] for x in lb if x["repo"] == r), default=0.0) for r in repos}
    cands = [r for r, _ in sorted(r_max.items(), key=lambda kv: (-kv[1], kv[0])) if any(x["repo"] == r and x["severity"] in ("CRITICAL", "HIGH") for x in lb)]
    pool, waves = set(cands), []
    while pool:
        s_r = next(r for r in cands if r in pool)
        pool.remove(s_r)
        rk = sorted(pool, key=lambda c: (-peers.get(s_r, {}).get(c, 0.0), -(1.0 if classify_sci_branch(c) == classify_sci_branch(s_r) else 0.0), -r_max[c], c))
        chosen = [s_r] + rk[: min(2 if len(pool) != 3 else 1, len(rk))]
        pool.difference_update(chosen)
        if len(pool) == 1 and len(chosen) < 3:
            chosen.append(pool.pop())
        if len(chosen) == 1 and len(repos) >= 2:
            chosen.append(next(r for r in repos if r != chosen[0]))
        wi = [x for x in lb if x["repo"] in chosen]
        gaps = [g for g in (("ABI parity + SHA drift" if ("shared-sdk" in chosen or "blockchain-abi" in chosen) and abi_p.get("abi_bundle_sha_drift") else ""), ("lockfile CVEs" if any(c in lock_r for c in chosen) else ""), ("direct-main PR template exemption" if any(c in direct_pr for c in chosen) else ""), f"{len(wi)} open findings") if g]
        waves.append({"wave_id": f"WAVE-{len(waves)+1:02d}", "repos": chosen, "repo_count": len(chosen), "max_criticality_score": round(max(r_max[c] for c in chosen), 2), "open_findings_count": len(wi), "primary_sci_branch": classify_sci_branch(s_r), "root_gap_summary": "; ".join(gaps), "official_task_uids": sorted({x["task_uid"] for x in wi if x["task_uid"]})[:6]})

    sci_rows, beta_rows, ent_rows = [], [], []
    for code, name_en in SCI_BRANCHES:
        b_rep, b_alg = [r for r in repos if classify_sci_branch(r) == code], [a for a in algo_rows if (classify_sci_branch(a[3], a[2]) if len(a) >= 18 else classify_sci_branch(a[2], a[1])) == code]
        b_op, b_hist = [x for x in lb if x["sci_branch"] == code], [hr for hr in hist_rows if classify_sci_branch(hr[1], hr[2]) == code]
        b_ch = sum(1 for x in b_op if x["severity"] in ("CRITICAL", "HIGH"))
        al, be = round(2.0 + len(b_rep) * 3.5 + len(b_hist) / 35.0, 2), round(1.0 + b_ch * 0.35, 2)
        dr, mu = sorted(rng.betavariate(al, be) for _ in range(400)), round(al / (al + be), 4)
        au: dict[str, float] = {r: 1.0 for r in b_rep}
        for hr in b_hist:
            for idx_p, p in enumerate(str(hr[9]).split(";")):
                pct = float(p.split("(")[1].split("%")[0]) if "%" in p and "(" in p else 50.0
                k = f"{hr[1]}:s{idx_p}"
                au[k] = au.get(k, 0.0) + max(0.1, pct / 10.0)
        tot = sum(au.values()) or 1.0
        hn = round(min(1.0, -sum((v / tot) * math.log(v / tot) for v in au.values() if v > 0) / math.log(max(2, len(au)))), 4)
        dens = round(len(b_alg) / max(1, len(b_rep)), 4)
        sci_rows.append([code, name_en, len(b_rep), len(b_alg), mu, hn, b_ch, round(sum(x["criticality_score"] for x in b_op) / max(1, len(b_op)), 2) if b_op else 0.0])
        beta_rows.append([code, mu, round(dr[10], 4), round(dr[389], 4), al, be, dens])
        ent_rows.append([code, hn, dens, round(len(b_rep) * 100.0 / n_repos, 2), round(len(b_op) * 100.0 / max(1, len(lb)), 2), max(1, len(au)), round((0.6 * hn + 0.4 * mu) * 100.0, 2)])

    d0, vel = len(open_f), max(4.5, round(len(comp_doc.get("completions") or []) / 45.0, 2))
    fan = [[f"Day_{d:02d}", *(lambda s: (s[150], s[240], s[285]))(sorted(max(0, d0 - sum(int(rng.gammavariate(vel, 1.0)) for _ in range(d))) for _ in range(300)) if d else [d0] * 300), round(max(0.0, d0 - vel * d), 2), vel, d] for d in (0, 5, 10, 15, 20, 30)]
    gm, base = (audit_summary_doc.get("governance_metrics_flat") or {"GPI": 93.0, "CDR": 100.0, "AOR": 100.0, "TTFG": 4.18, "BRI": 35.37, "CCR": 100.0, "DCR": 93.0}), {"GPI": (91.0, 3.0), "CDR": (98.0, 2.0), "AOR": (98.0, 2.0), "TTFG": (4.5, 0.8), "BRI": (38.0, 5.0), "CCR": (98.0, 2.0), "DCR": (91.0, 3.0)}
    z_rows = [[mk, round(((base[mk][0] - float(gm.get(mk, base[mk][0]))) if mk in ("TTFG", "BRI") else (float(gm.get(mk, base[mk][0])) - base[mk][0])) / base[mk][1], 4), 2.0, -2.0, 3.0, -3.0, round(float(gm.get(mk, base[mk][0])), 2)] for mk in ("GPI", "CDR", "AOR", "TTFG", "BRI", "CCR", "DCR")]
    dag = [[r, bri[r], round(p_casc[r] * 100.0, 2), r_max[r], len(by_r.get(r, [])), len(anc.get(r, [])), len(desc.get(r, set()))] for r in sorted(repos, key=lambda x: (-r_max[x], -bri[x], x))[:12]]
    return {"sci_rows": sci_rows, "beta_rows": beta_rows, "markov_rows": markov, "dag_rows": dag, "fan_rows": fan, "entropy_rows": ent_rows, "z_rows": z_rows, "critical_issues_leaderboard": lb, "coupled_remediation_waves": waves}
