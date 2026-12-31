"""Constitutional Wave-Layer Isolation Policy & Anti-Stale-Merge Guard (INC-24; <= 110 LOC)."""
from __future__ import annotations
from typing import Any
from sheets_compiler.probabilistic_engine import classify_sci_branch
CANONICAL_SUBLAYER_ORDER: tuple[tuple[str, str], ...] = (
    ("GOV-WAVE-01", "L0"),
    ("GOV-WAVE-02", "L1"),
    ("GOV-WAVE-03", "L2a"),
    ("GOV-WAVE-04", "L2b"),
    ("GOV-WAVE-05", "L2c"),
)
def resolve_gov_sublayer_map(gov_cfg: dict[str, Any]) -> tuple[dict[str, int], dict[str, str], dict[str, str]]:
    ranks, sublayers, wave_by_repo = {}, {}, {}
    for entry in gov_cfg.get("repositories") or []:
        if not isinstance(entry, dict) or not entry.get("slug"):
            continue
        slug, rk = str(entry["slug"]), int(entry.get("layer_rank") or 99)
        ranks[slug] = rk
        sl = str(entry.get("wave_sublayer") or ("L0" if rk <= 5 or rk == 7 else ("L1" if rk <= 9 else ("L2a" if rk <= 11 else ("L2b" if rk <= 13 else "L2c")))))
        cw = str(entry.get("canonical_gov_wave") or dict((v, k) for k, v in CANONICAL_SUBLAYER_ORDER).get(sl, "GOV-WAVE-05"))
        sublayers[slug], wave_by_repo[slug] = sl, cw
    return ranks, sublayers, wave_by_repo
def _make_wave_entry(
    wave_id: str, tier: str, chosen: list[str], r_max: dict[str, float],
    by_r: dict[str, list[dict[str, Any]]], leases: dict[str, list[str]],
) -> dict[str, Any]:
    wi = [x for r in chosen for x in (by_r.get(r) or [])]
    uids = sorted({str(x["task_uid"]) for x in wi if x.get("task_uid")} | {u for r in chosen for u in leases.get(r, [])})
    return {
        "wave_id": wave_id,
        "tier": tier,
        "repos": chosen,
        "repo_count": len(chosen),
        "max_criticality_score": round(max(float(r_max.get(c, 0.0)) for c in chosen), 2),
        "open_findings_count": len(wi),
        "primary_sci_branch": classify_sci_branch(chosen[0]),
        "root_gap_summary": f"{len(wi)} open signals ({', '.join(chosen)})",
        "official_task_uids": uids[:8],
    }
def build_isolated_waves(
    gov_cfg: dict[str, Any], dao_prompts: dict[str, Any], r_max: dict[str, float],
    topo: dict[str, int], by_r: dict[str, list[dict[str, Any]]], peers: dict[str, set[str]],
    leases: dict[str, list[str]],
) -> list[dict[str, Any]]:
    ranks, sublayers, _ = resolve_gov_sublayer_map(gov_cfg)
    waves: list[dict[str, Any]] = []
    for wid, sl in CANONICAL_SUBLAYER_ORDER:
        open_in_sl = [r for r in r_max if sublayers.get(r) == sl]
        if not open_in_sl:
            continue
        voted = [str(x) for x in ((dao_prompts.get(wid) or {}).get("coupled_repos") or []) if sublayers.get(str(x)) == sl]
        voted_set = set(voted)
        rest = sorted([r for r in open_in_sl if r not in voted_set], key=lambda r: (ranks.get(r, 99), topo.get(r, 999), -r_max[r], r))
        waves.append(_make_wave_entry(wid, "TIER_0_GOVERNANCE", voted + rest, r_max, by_r, leases))
    prod_pool = {r for r in r_max if r not in ranks}
    prod_waves: list[dict[str, Any]] = []
    w1_voted = [str(x) for x in ((dao_prompts.get("WAVE-01") or {}).get("coupled_repos") or []) if str(x) in prod_pool]
    if w1_voted:
        prod_pool.difference_update(w1_voted)
        prod_waves.append(_make_wave_entry("WAVE-01", "TIER_1_PRODUCT", w1_voted, r_max, by_r, leases))
    ordered_prod = [r for r, _ in sorted(((r, r_max[r]) for r in prod_pool), key=lambda kv: (-kv[1], kv[0]))]
    while prod_pool:
        seed = next(r for r in ordered_prod if r in prod_pool)
        prod_pool.remove(seed)
        rk = sorted(prod_pool, key=lambda c: (-(1 if c in peers.get(seed, set()) else 0), -(1 if classify_sci_branch(c) == classify_sci_branch(seed) else 0), -r_max[c], c))
        take_n = 1 if len(prod_pool) == 3 else min(2, len(rk))
        chosen = sorted([seed] + rk[:take_n], key=lambda r: (topo.get(r, 999), -r_max[r], r))
        prod_pool.difference_update(chosen)
        wid = f"WAVE-{len(prod_waves) + 1:02d}"
        prod_waves.append(_make_wave_entry(wid, "TIER_1_PRODUCT", chosen, r_max, by_r, leases))
    return waves + prod_waves
def has_open_wave_work(findings_val: Any, uids_val: Any, open_task_uids: set[str] | None = None) -> bool:
    f_toks = [x.strip() for x in (findings_val if isinstance(findings_val, list) else str(findings_val or "").split(",")) if str(x).strip()]
    if f_toks:
        return True
    if open_task_uids:
        u_toks = {str(x).strip().upper() for x in (uids_val if isinstance(uids_val, list) else str(uids_val or "").split(",")) if str(x).strip()}
        if u_toks & open_task_uids:
            return True
    return False
def scrub_stale_merged_state(ex: dict[str, Any] | None, open_work: bool, row_tokens: list[str] | None = None) -> dict[str, Any]:
    if not ex:
        return {}
    st = str(ex.get("ready_state") or ex.get("status") or "").strip().upper()
    lg = str(ex.get("merge_execution_log") or "").strip().upper()
    if st == "STAGED_ON_STAGING":
        return dict(ex)
    if open_work and (st == "MERGED" or lg.startswith("MERGED @") or bool(ex.get("merge_commit_sha"))):
        cov = {str(x).strip().upper() for x in (ex.get("covered_tokens") or []) if str(x).strip()}
        req = {str(x).strip().upper() for x in (row_tokens or []) if str(x).strip()}
        if not cov or not req or not req.issubset(cov):
            return {}
    return dict(ex)
