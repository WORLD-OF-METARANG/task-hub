"""Zero-Prompt Auto-RCA Pre-Flight Analyzer, Multi-Source Telemetry & BOT-1001 Dispatch Specs (<= 120 LOC)."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
from typing import Any

KNOWN_OPEN_PR_CONFLICTS: dict[str, list[str]] = {
    "core-microservices": ["core-microservices#242", "core-microservices#271"],
    "faqhub-api": ["faqhub-api#33"],
}
_MICRO_DIR_CAPS: tuple[tuple[str, int], ...] = (("scripts/sheets-modules", 135), ("scripts/sheets_compiler", 300), ("worker/src", 300))


def _rj(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _detect_ci_actions_v2_status(org_root: Path, persisted: dict[str, Any]) -> str:
    ci_dir = org_root / "ci-actions"
    if (ci_dir / ".git").exists():
        try:
            h = subprocess.run(["git", "-C", str(ci_dir), "rev-parse", "--short=8", "HEAD"], capture_output=True, text=True, check=False, timeout=4).stdout.strip()
            v = subprocess.run(["git", "-C", str(ci_dir), "rev-parse", "--short=8", "v2"], capture_output=True, text=True, check=False, timeout=4).stdout.strip()
            if h and v:
                return f"HEALTHY (@v2==main=={h})" if h == v else f"ACTIVE_TAG_DRIFT (@v2={v} != main={h})"
        except OSError:
            pass
    return str(((persisted.get("control_plane") or {}).get("ci_actions_v2_tag_status")) or "ACTIVE_TAG_DRIFT (@v2!=main)")


def _scan_repo_loc_headroom(repo_dir: Path) -> list[str]:
    if not repo_dir.is_dir():
        return []
    warns: list[str] = []
    for sub, cap in _MICRO_DIR_CAPS:
        sdir = repo_dir / sub
        for fp in (sorted(sdir.iterdir()) if sdir.is_dir() else []):
            if fp.is_file() and fp.suffix in (".py", ".gs", ".js", ".ts"):
                loc = len(fp.read_text(encoding="utf-8", errors="ignore").splitlines())
                eff_cap = 135 if (sub == "scripts/sheets_compiler" and loc <= 135 and fp.name not in ("core_tabs.py", "extended_tabs.py", "gcp_auth.py", "matrix_merger.py")) else cap
                if loc >= int(eff_cap * 0.92):
                    warns.append(f"{fp.name}:{loc}/{eff_cap}")
    return warns[:4]


def build_auto_rca_preflight(
    hub_root: Path, org_root: Path, reg_doc: dict[str, Any], signals: dict[str, Any], algo_rows: list[list[Any]],
) -> dict[str, Any]:
    repos_list = [r for r in (reg_doc.get("repositories") or []) if isinstance(r, dict) and r.get("name")]
    n_repos = len(repos_list)
    has_siblings = all((org_root / r).is_dir() for r in ("repo-topology", "shared-contracts", "ci-actions"))
    persisted = (_rj(hub_root / "ledger/live_governance_signals.json") or _rj(hub_root / "ledger/sheets/live_governance_signals.json")).get("auto_rca_preflight") or {}
    gas_doc, cit_doc = _rj(hub_root / "ledger/apps_script_health.json"), _rj(hub_root / "ledger/citizen_impact_cache.json")
    dao_doc, rca_doc = _rj(hub_root / "ledger/dao_prompt_votes.json"), _rj(hub_root / "ledger/rca-triage-ledger.json")
    wf_dir = hub_root / ".github/workflows"
    wf_cnt = len(list(wf_dir.glob("*.yml"))) if wf_dir.is_dir() else int(((persisted.get("control_plane") or {}).get("hub_workflows_count")) or 13)
    v2_status = _detect_ci_actions_v2_status(org_root, persisted)
    gas_inc, gas_mods = len(gas_doc.get("open_incidents") or []), int(gas_doc.get("module_count") or 9)
    cit_cnt, dao_prompts = len((cit_doc.get("citizens") or {})), len((dao_doc.get("prompts") or {}))
    conflict_total = sum(len(v) for v in KNOWN_OPEN_PR_CONFLICTS.values())

    control_plane = {
        "hub_workflows_count": wf_cnt,
        "github": f"GitHub:{n_repos}repos/{wf_cnt}hub-wf/conflictPRs={conflict_total}",
        "cloudflare": f"Cloudflare:Worker(/health+/api/sheets-merge-dispatch)+DAO({dao_prompts}-prompts)",
        "google": f"Google:16TabSheets+AppsScript({gas_mods}.gs,inc={gas_inc})+CloudLog(>=08:05Z)+GSC(05:00Z)",
        "citizen_api": f"CitizenAPI:api.metarang.com(cached={cit_cnt},burn=236.9586)",
        "ci_actions_v2_tag_status": v2_status,
        "bot1001_ready_workflows": ["gsc-daily-intake-and-bot1001.yml", "bot-1001-pr-responder.yml"],
    }
    control_plane["summary_line"] = " | ".join((control_plane["github"], control_plane["cloudflare"], control_plane["google"], control_plane["citizen_api"]))

    algos_by_repo: dict[str, list[str]] = {}
    for row in algo_rows:
        if len(row) >= 6 and str(row[2]) and str(row[5]) == "LOCKED":
            algos_by_repo.setdefault(str(row[2]), []).append(f"{row[0]}:{str(row[4]).split('(')[0]}")
    rca_by_repo: dict[str, list[str]] = {}
    for rec in (rca_doc.get("records") or {}).values():
        slug = str(rec.get("source_issue") or "").split("#")[0].replace("WORLD-OF-METARANG/", "").strip("/")
        if slug and rec.get("task_uid"):
            rca_by_repo.setdefault(slug, []).append(str(rec["task_uid"]))

    persisted_cards, repo_cards = (persisted.get("repo_cards") or {}), {}
    for rp in sorted(repos_list, key=lambda x: str(x["name"])):
        slug, dokploy = str(rp["name"]), bool(rp.get("dokploy_stage_enabled"))
        br = str(rp.get("stage_branch") or "staging") if dokploy else "main"
        stage_rule, conflicts = (f"{br}->K6->main" if dokploy else "direct->main"), list(KNOWN_OPEN_PR_CONFLICTS.get(slug) or [])
        ast_locks = sorted(algos_by_repo.get(slug) or [])
        headroom = _scan_repo_loc_headroom(org_root / slug) if has_siblings else list((persisted_cards.get(slug) or {}).get("loc_headroom_warnings") or [])
        parts = [f"STAGE11={stage_rule}", f"AST={len(ast_locks)}({','.join(a.split(':')[0] for a in ast_locks[:3]) or 'none'})"]
        if conflicts:
            parts.append(f"CONFLICT_PRS={','.join(conflicts)}")
        if headroom:
            parts.append(f"LOC_WARN={','.join(headroom[:2])}")
        parts.append("BOT-1001=gsc-daily-intake-and-bot1001.yml:bot1001_dispatch")
        repo_cards[slug] = {
            "target_branch": br, "gov_stage_11_flow": stage_rule, "open_pr_conflicts": conflicts,
            "rca_escalations": sorted(set(rca_by_repo.get(slug) or [])), "ast_locked_symbols": ast_locks,
            "loc_headroom_warnings": headroom, "bot1001_dispatch": f"workflow: gsc-daily-intake-and-bot1001.yml | mode: bot1001_dispatch | target: {slug}@{br}",
            "inline_card": " | ".join(parts),
        }
    preflight = {"schema_version": "AUTO_RCA_PREFLIGHT_V1", "control_plane": control_plane, "repo_cards": repo_cards}
    signals["auto_rca_preflight"] = preflight
    return preflight
