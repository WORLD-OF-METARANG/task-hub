"""Companion module slice_03 for sync_master_sheets_ledgers.py."""
from __future__ import annotations

from typing import Any
import re
from sheets_ledger_sync.slice_01 import CONTROL_PLANE_WEIGHTS, DEVICE_TIER_MAP, STACK_TTFG_MINUTES
def compute_seven_governance_metrics(
    repositories: list[dict[str, Any]],
    operational_health_pct: float = 100.0,
    readme_merged_count: int | None = None,
    readme_staged_count: int | None = None,
) -> dict[str, Any]:
    """Computes the 7 ratified governance metrics dynamically across N active repositories."""
    n = max(1, len(repositories))
    by_slug = {str(r.get("repo_slug") or r.get("name") or "").strip(): r for r in repositories if (r.get("repo_slug") or r.get("name"))}
    total_cp_weight = sum(CONTROL_PLANE_WEIGHTS.values())
    gpi_sum = 0.0
    cp_breakdown = []
    for cp_slug, weight in CONTROL_PLANE_WEIGHTS.items():
        rec = by_slug.get(cp_slug)
        readiness = float(rec.get("stability_score_pct", 90.0)) if rec else 0.0
        gpi_sum += (weight / total_cp_weight) * readiness
        cp_breakdown.append({
            "repo_slug": cp_slug,
            "weight_pct": weight,
            "readiness_pct": round(readiness, 1),
            "weighted_contribution": round((weight / total_cp_weight) * readiness, 3),
            "present": rec is not None,
        })
    gpi_pct = round(gpi_sum, 2)

    shared_adopted = sum(1 for r in repositories if r.get("ci_profile") or r.get("dossier_status") == "STAGED_IN_5_VAULTS")
    cdr_pct = round((shared_adopted / n) * 100.0, 2)

    branches = {str(r.get("science_branch") or "unassigned").strip().lower() for r in repositories}
    distinct_branches = len([b for b in branches if b != "unassigned"])
    clean_boundaries = len({(str(r.get("repo_slug") or r.get("name") or "").lower(), str(r.get("science_branch") or "").lower()) for r in repositories})
    balance_factor = min(1.0, distinct_branches / 7.0) if n >= 7 else 1.0
    aor_pct = round((clean_boundaries / n) * 100.0 * (0.92 + 0.08 * balance_factor), 2)

    def _bucket(r: dict[str, Any]) -> str:
        t = f"{r.get('ci_profile', '')} {r.get('layer', '')}".lower()
        if "unity" in t or "3d" in t and "shop" not in t:
            return "unity-3d"
        if "foundry" in t or "solidity" in t or "hardhat" in t:
            return "solidity-foundry"
        if "php" in t or "laravel" in t:
            return "php-laravel"
        if "go" in t:
            return "go"
        if "python" in t:
            return "python"
        if "worker" in t or "cloudflare" in t:
            return "cloudflare-workers"
        if "node" in t or "next" in t or "react" in t:
            return "node"
        if "declarative" in t or "actions" in t:
            return "declarative-schema-or-ci"
        return "multi-stack"

    ttfg_min = round(sum(STACK_TTFG_MINUTES.get(_bucket(r), 3.5) for r in repositories) / n, 2)
    cp_present = sum(1 for s in CONTROL_PLANE_WEIGHTS if s in by_slug)
    bri_score = round(min(100.0, max(5.0, (cp_present / n) * 100.0 * 1.45)), 2)

    merged_c = int(readme_merged_count) if readme_merged_count is not None else sum(1 for r in repositories if r.get("readme_pr_status") == "MERGED")
    staged_c = int(readme_staged_count) if readme_staged_count is not None else sum(1 for r in repositories if r.get("readme_pr_status") == "OPEN_PR")
    readme_cascade_pct = min(100.0, ((merged_c + 0.5 * staged_c) / n) * 100.0)
    ccr_pct = round(0.40 * float(operational_health_pct) + 0.35 * cdr_pct + 0.25 * readme_cascade_pct, 2)

    dcr_weighted = 0.0
    dcr_tiers = {}
    for tid, meta in DEVICE_TIER_MAP.items():
        matched = [by_slug[s] for s in meta["enabling_repos"] if s in by_slug]
        if matched:
            tier_readiness = sum(float(m.get("stability_score_pct", 88.0)) for m in matched) / len(matched)
            coverage = len(matched) / max(1, len(meta["enabling_repos"]))
            tier_reach = round(min(100.0, tier_readiness * (0.5 + 0.5 * coverage)), 2)
        else:
            tier_reach = 0.0
        dcr_weighted += meta["weight"] * tier_reach
        dcr_tiers[tid] = {"label": meta["label"], "matched_repos": len(matched), "target_repos": len(meta["enabling_repos"]), "reach_pct": tier_reach}
    dcr_pct = round(dcr_weighted, 2)

    return {
        "schema_version": "1.0.0",
        "dynamic_n_repositories": n,
        "control_plane_weights_pct": dict(CONTROL_PLANE_WEIGHTS),
        "control_plane_weights_sum_pct": round(total_cp_weight, 2),
        "metrics": {
            "GPI": {"name": "Governance Participation Index", "unit": "%", "value": gpi_pct},
            "CDR": {"name": "Commonality & Deduplication Ratio", "unit": "%", "value": cdr_pct},
            "AOR": {"name": "Architectural Overlap Score", "unit": "%", "value": aor_pct},
            "TTFG": {"name": "Time-To-First-Green", "unit": "minutes", "value": ttfg_min},
            "BRI": {"name": "Blast-Radius Impact", "unit": "score_0_100", "value": bri_score},
            "CCR": {"name": "Cascade Convergence Rate", "unit": "%", "value": ccr_pct},
            "DCR": {"name": "Device Compatibility Reach (Tier 1-4 IoT/Edge/Web/XR)", "unit": "%", "value": dcr_pct},
        },
        "control_plane_breakdown": cp_breakdown,
        "device_tier_breakdown": dcr_tiers,
    }

def count_pure_prose_words(md: str) -> int:
    s = re.sub(r"```[\s\S]*?```", " ", str(md or ""))
    s = re.sub(r"<!--[\s\S]*?-->", " ", s)
    s = re.sub(r"^\|.*\|$", " ", s, flags=re.MULTILINE)
    s = re.sub(r"https?://\S+", " ", s)
    s = re.sub(r"[#>*_`~\[\]()]", " ", s)
    return len([w for w in s.strip().split() if len(w) > 1])
