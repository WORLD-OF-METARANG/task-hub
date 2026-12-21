#!/usr/bin/env python3
"""Audit-Bottleneck Priority Scorer & Quadratic (2 -> 4 -> 16 -> Convergence) Task Cascade Engine.

Ranks all N (41+) WORLD-OF-METARANG repositories by infrastructure bottleneck severity
using `audit-engine/catalog/**/technical-analysis.json` and `code-graph` snapshots, then
synthesizes a deterministic `2 -> 4 -> 16 -> Convergence` micro-task cascade tree.

SAFETY GUARDRAIL:
  `MFL_CASCADE_AUTO_SPAWN_ENABLED` defaults to `False`. No live GitHub issues or Bale
  notifications are emitted unless explicitly unlocked after Architect wave-0 sign-off.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ORG_ROOT = ROOT.parent

MAX_WAVE_FANOUT = 16
WAVE_FANOUT_SCHEDULE = (2, 4, 16)
MFL_CASCADE_AUTO_SPAWN_ENABLED = os.environ.get("MFL_CASCADE_AUTO_SPAWN_ENABLED", "false").strip().lower() == "true"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _find_analysis(org_root: Path, slug: str) -> dict[str, Any]:
    catalog = org_root / "audit-engine" / "catalog"
    if not catalog.is_dir():
        return {}
    for p in catalog.glob(f"*/{slug}/technical-analysis.json"):
        return _load_json(p)
    return {}


def score_repo_bottleneck(org_root: Path, repo_slug: str) -> dict[str, Any]:
    """Compute deterministic 0-100 bottleneck priority score for a repository."""
    analysis = _find_analysis(org_root, repo_slug)
    snap = _load_json(org_root / "code-graph" / "snapshots" / "repos" / f"{repo_slug}.symbols.json")
    meta = analysis.get("metadata") or {}
    ast_m = analysis.get("ast_metrics") or {}
    findings = (
        analysis.get("security_and_ci_findings")
        or analysis.get("security_findings")
        or analysis.get("active_alerts")
        or []
    )
    readiness = float(meta.get("audit_readiness_pct", 90.0))
    test_cases = int(ast_m.get("test_case_count", 0))
    source_loc = int(ast_m.get("source_and_workflow_loc", 0))
    symbols = snap.get("symbols") if isinstance(snap.get("symbols"), list) else []
    crit = [f for f in findings if str(f.get("severity", "")).upper() == "CRITICAL"]
    high = [f for f in findings if str(f.get("severity", "")).upper() == "HIGH"]
    med = [f for f in findings if str(f.get("severity", "")).upper() == "MEDIUM"]

    readiness_gap = max(0.0, 100.0 - readiness)
    test_penalty = 18.0 if (source_loc > 100 and test_cases == 0) else (8.0 if test_cases < 3 and source_loc > 250 else 0.0)
    score = round(min(100.0, readiness_gap * 1.6 + len(crit) * 14.0 + len(high) * 7.5 + test_penalty), 2)

    return {
        "repo_slug": repo_slug,
        "science_branch": str(meta.get("science_branch") or "ai-mcp-graph"),
        "criticality_tier": str(meta.get("criticality_tier") or "Tier-2-Core-Domain"),
        "bottleneck_score": score,
        "audit_readiness_pct": readiness,
        "critical_count": len(crit),
        "high_count": len(high),
        "medium_count": len(med),
        "test_case_count": test_cases,
        "source_loc": source_loc,
        "indexed_symbols": len(symbols),
        "findings": [
            {
                "id": str(f.get("id") or f"ALERT-{idx+1}"),
                "severity": str(f.get("severity") or "MEDIUM").upper(),
                "location": str(f.get("location") or ""),
                "summary": str(f.get("summary") or f.get("description") or f.get("title") or "")[:180],
            }
            for idx, f in enumerate(findings)
        ],
    }


def rank_all_repos(org_root: Path = ORG_ROOT) -> list[dict[str, Any]]:
    """Rank all active repositories in task-hub repo-registry.json by bottleneck priority."""
    reg = _load_json(ROOT / "schema" / "repo-registry.json")
    slugs = [str(r.get("name") or r.get("repo_slug") or "").strip() for r in reg.get("repositories", [])]
    slugs = [s for s in slugs if s]
    if "multiverse-foundation" not in slugs:
        slugs.append("multiverse-foundation")
    ranked = [score_repo_bottleneck(org_root, slug) for slug in slugs]
    ranked.sort(key=lambda r: (-r["bottleneck_score"], r["audit_readiness_pct"], r["repo_slug"]))
    for rank, item in enumerate(ranked, start=1):
        item["priority_rank"] = rank
    return ranked


def is_atomic_leaf(task_spec: dict[str, Any]) -> bool:
    """Detect whether a sliced task has converged to an atomic single-PR leaf."""
    return (
        int(task_spec.get("estimated_files", 1)) <= 3
        and int(task_spec.get("estimated_loc", 80)) <= 200
        and bool(task_spec.get("single_verification_cmd"))
    )


def build_quadratic_cascade_tree(
    repo_report: dict[str, Any],
    epic_uid: str = "EP-MFL-CORE-00",
    auto_spawn_enabled: bool = False,
) -> dict[str, Any]:
    """Generate a deterministic 2 -> 4 -> 16 -> Convergence cascade tree for a repository."""
    slug = repo_report["repo_slug"]
    findings = repo_report.get("findings") or []
    slug_tag = slug.upper().replace(".", "ORG").replace("-", "_")

    def _finding(idx: int, fallback_id: str, fallback_loc: str) -> dict[str, str]:
        if idx < len(findings):
            return findings[idx]
        return {"id": fallback_id, "severity": "HIGH", "location": fallback_loc, "summary": f"Harden {fallback_loc}"}

    w1_tracks = [
        ("SEC-RUNTIME", "Security & Critical Runtime Hardening", _finding(0, f"SEC-{slug_tag}-01", "src/")),
        ("CI-TESTS", "Zero-Override CI Gate & Automated Test Convergence", _finding(1, f"SEC-{slug_tag}-02", ".github/workflows/metarang-core.yml")),
    ]
    wave1 = []
    wave2 = []
    wave3 = []

    for i, (code, label, fnd) in enumerate(w1_tracks, start=1):
        w1_id = f"MR-MFL-{slug_tag}-W1-{i:02d}"
        wave1.append({
            "task_uid": w1_id,
            "wave": 1,
            "parent": epic_uid,
            "track": code,
            "title": f"[{w1_id}] {slug}: {label} ({fnd['id']})",
            "target_location": fnd["location"] or "src/",
            "severity": fnd["severity"],
            "estimated_files": 8,
            "estimated_loc": 450,
            "atomic_leaf": False,
        })
        sub_pairs = (
            [("AUTH-BOUNDARY", "Auth / Input Boundary Hardening"), ("SECRET-CRYPTO", "Secret, Crypto & SAST Remediation")]
            if i == 1
            else [("WORKFLOW-PIN", "Workflow SHA Pinning & Sequential AI Queue"), ("UNIT-HARNESS", "Deterministic Unit & Regression Test Harness")]
        )
        for j, (sub_code, sub_label) in enumerate(sub_pairs, start=1):
            w2_idx = (i - 1) * 2 + j
            w2_id = f"MR-MFL-{slug_tag}-W2-{w2_idx:02d}"
            sub_fnd = _finding(w2_idx - 1, f"SEC-{slug_tag}-{w2_idx:02d}", fnd["location"] or "src/")
            wave2.append({
                "task_uid": w2_id,
                "wave": 2,
                "parent": w1_id,
                "track": sub_code,
                "title": f"[{w2_id}] {slug}: {sub_label} ({sub_fnd['id']})",
                "target_location": sub_fnd["location"] or "src/",
                "estimated_files": 4,
                "estimated_loc": 240,
                "atomic_leaf": False,
            })
            leaf_kinds = [
                ("PATCH", "Minimal Code / Config Fix", 2, 95),
                ("NEG-TEST", "Negative & Boundary Regression Test", 1, 80),
                ("SCHEMA-LOCK", "Contract / Schema Parity Assertion", 1, 60),
                ("DOC-HANDOFF", "Bilingual Task Handoff & Evidence Sync", 2, 70),
            ]
            for k, (l_code, l_label, est_f, est_loc) in enumerate(leaf_kinds, start=1):
                w3_idx = (w2_idx - 1) * 4 + k
                if len(wave3) >= MAX_WAVE_FANOUT:
                    break
                w3_id = f"MR-MFL-{slug_tag}-W3-{w3_idx:02d}"
                leaf = {
                    "task_uid": w3_id,
                    "wave": 3,
                    "parent": w2_id,
                    "track": l_code,
                    "title": f"[{w3_id}] {slug}: {l_label} for {sub_code}",
                    "estimated_files": est_f,
                    "estimated_loc": est_loc,
                    "single_verification_cmd": True,
                }
                leaf["atomic_leaf"] = is_atomic_leaf(leaf)
                wave3.append(leaf)

    converged = all(item["atomic_leaf"] for item in wave3) and len(wave3) <= MAX_WAVE_FANOUT
    return {
        "schema_version": "1.0.0",
        "epic_uid": epic_uid,
        "repo_slug": slug,
        "bottleneck_score": repo_report["bottleneck_score"],
        "audit_readiness_pct": repo_report["audit_readiness_pct"],
        "auto_spawn_enabled": bool(auto_spawn_enabled),
        "max_wave_fanout": MAX_WAVE_FANOUT,
        "topology": "2 -> 4 -> 16 -> Convergence",
        "idempotency_keys": {
            "wave_1": f"mfl_wave_spawned:{slug}:{epic_uid}:1",
            "wave_2": f"mfl_wave_spawned:{slug}:{epic_uid}:2",
            "wave_3": f"mfl_wave_spawned:{slug}:{epic_uid}:3",
        },
        "waves": {
            "wave_1": wave1,
            "wave_2": wave2,
            "wave_3": wave3,
        },
        "convergence": {
            "converged_to_atomic_leaves": converged,
            "wave_counts": [len(wave1), len(wave2), len(wave3)],
            "wave_4_spawn_suppressed": converged,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rank 41 repos by audit bottleneck and dry-run 2->4->16 cascade.")
    parser.add_argument("--org-root", type=Path, default=ORG_ROOT)
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--repo", default="", help="Generate full 2->4->16 tree for specific repo (defaults to #1 bottleneck)")
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args(argv)

    ranked = rank_all_repos(args.org_root)
    target = next((r for r in ranked if r["repo_slug"] == args.repo), ranked[0]) if ranked else {}
    tree = build_quadratic_cascade_tree(target, auto_spawn_enabled=MFL_CASCADE_AUTO_SPAWN_ENABLED) if target else {}
    out = {
        "auto_spawn_enabled": MFL_CASCADE_AUTO_SPAWN_ENABLED,
        "total_repositories": len(ranked),
        "top_bottlenecks": ranked[: args.top],
        "sample_cascade_tree": tree,
    }
    payload = json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    if args.out_json:
        args.out_json.write_text(payload, encoding="utf-8", newline="\n")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
