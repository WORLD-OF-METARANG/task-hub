"""Cross-repo topology, code-graph, 21-day commits & Code Scanning correlator (GOV-RCA-12)."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import HUB_ROOT, ORG_NAME, ORG_ROOT
from .github_client import gh_request
from .signal_collector import load_active_repo_registry

_RCA_META = (
    json.loads((HUB_ROOT / "schema" / "repo-domain-metadata.json").read_text(encoding="utf-8")).get("rca_correlator") or {}
    if (HUB_ROOT / "schema" / "repo-domain-metadata.json").is_file()
    else {}
)
_TOPO_REPO = str(_RCA_META.get("topology_repo") or "")
_CG_REPO = str(_RCA_META.get("code_graph_repo") or "")
_PRIMARY_BACKEND_REPO = str(_RCA_META.get("primary_backend_repo") or "")
EDGES_LOCAL_PATH = ORG_ROOT / _TOPO_REPO / "topology" / "edges.json"
CODE_GRAPH_LOCAL_DIR = ORG_ROOT / _CG_REPO / "snapshots" / "repos"
EXCLUDED_RUNTIME_UPSTREAMS = frozenset(_RCA_META.get("excluded_runtime_upstreams") or [])


def load_topology_edges(edges_path: Path = EDGES_LOCAL_PATH, allow_network: bool = True) -> list[dict[str, Any]]:
    if edges_path.is_file():
        return (json.loads(edges_path.read_text(encoding="utf-8")).get("edges")) or []
    if not allow_network:
        return []
    status, data = gh_request("GET", f"https://raw.githubusercontent.com/{ORG_NAME}/repo-topology/main/topology/edges.json")
    return (data.get("edges") or []) if status == 200 and isinstance(data, dict) else []


def load_code_graph_symbols(
    repo: str,
    clusters: list[str],
    *,
    snapshots_dir: Path = CODE_GRAPH_LOCAL_DIR,
    allow_network: bool = True,
) -> list[str]:
    """Extract top relevant indexed AST symbols from code-graph snapshot."""
    local_fp = snapshots_dir / f"{repo}.symbols.json"
    data: dict[str, Any] = {}
    if local_fp.is_file():
        data = json.loads(local_fp.read_text(encoding="utf-8"))
    elif allow_network:
        status, payload = gh_request(
            "GET",
            f"https://raw.githubusercontent.com/{ORG_NAME}/code-graph/main/snapshots/repos/{repo}.symbols.json",
        )
        if status == 200 and isinstance(payload, dict):
            data = payload

    kw_map = {
        "auth_login_tunnel": ("auth", "login", "oauth", "redirect", "sso", "session", "cookie", "token"),
        "calendar_event_media": ("calendar", "event", "image", "media", "revalidate", "upload", "news"),
        "shop_3d_category": ("category", "categories", "shop", "catalog", "product"),
    }
    keywords = tuple(k for c in clusters for k in kw_map.get(c, ())) or ("handler", "service", "route", "api")
    matched: list[str] = []
    for sym in (data.get("symbols") or []):
        name, path = str(sym.get("name") or ""), str(sym.get("file") or sym.get("path") or "")
        if any(k in f"{path}:{name}".lower() for k in keywords):
            entry = f"{path}::{name}" if path and name else (path or name)
            if entry not in matched:
                matched.append(entry)
        if len(matched) >= 6:
            break
    return matched


def fetch_recent_commits_21d(repo: str, token: str | None = None, *, days: int = 21) -> list[dict[str, str]]:
    """Inspect recent 21-day commit window on a repository via GitHub REST API."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    status, data = gh_request("GET", f"repos/{ORG_NAME}/{repo}/commits?since={since}&per_page=8", token=token)
    if status != 200 or not isinstance(data, list):
        return []
    return [
        {
            "sha": str(c.get("sha") or "")[:10],
            "date": str((((c.get("commit") or {}).get("author")) or {}).get("date") or ""),
            "message": str(((c.get("commit") or {}).get("message")) or "").splitlines()[0][:110],
        }
        for c in data[:5]
    ]


def classify_code_scanning_alert(alert: dict[str, Any], repo: str) -> dict[str, Any]:
    """Classify a Code Scanning alert (including core-microservices #107..#110 forensic triage)."""
    num = int(alert.get("number") or 0)
    rule = alert.get("rule") or {}
    rule_id = str(rule.get("id") or "")
    inst = alert.get("most_recent_instance") or {}
    loc = inst.get("location") or {}
    path, line = str(loc.get("path") or ""), int(loc.get("start_line") or 0)
    msg = str(((inst.get("message") or {}).get("text")) or rule.get("description") or "")
    verdict, note = "GENUINE_SECURITY_OR_CONTRACT_FINDING", "Verified open Code Scanning alert."
    if repo == _PRIMARY_BACKEND_REPO:
        if "oauth_redirect.go" in path or "auth-redirect-exact" in rule_id.lower() or num == 108:
            verdict = "GENUINE_ROOT_CAUSE_AUTH_REDIRECT_EXACT"
            note = "Blocks deep-link OAuth subpaths (e.g. /fa/news/admin) via strict single-origin string equality instead of origin allowlist."
        elif "auth-citizen-id-case" in rule_id.lower() or num in {107, 109, 110}:
            if "hm-0000000" in msg.lower():
                verdict = "PRE_CI_ACTIONS_36_PLACEHOLDER_HIT"
                note = "Pre-ci-actions#36 placeholder sentinel regex hit."
            else:
                verdict = "GENUINE_CITIZEN_ID_SQL_CASE_FINDING"
                note = "Persists post-ci-actions#36: hardcoded lowercase 'hm-2000000' SQL filter without LOWER()/UPPER()."
    return {
        "repo": repo, "number": num, "state": str(alert.get("state") or "open"),
        "rule_id": rule_id, "path": path, "line": line, "verdict": verdict, "note": note,
        "html_url": str(alert.get("html_url") or f"https://github.com/{ORG_NAME}/{repo}/security/code-scanning/{num}"),
    }


def inspect_code_scanning_alerts(
    repo: str,
    token: str | None = None,
    *,
    allow_network: bool = True,
) -> dict[str, Any]:
    """Read-only Code Scanning alert inspection with graceful 403/offline fallback."""
    alerts_out: list[dict[str, Any]] = []
    api_status = "offline"
    if allow_network:
        status, payload = gh_request("GET", f"repos/{ORG_NAME}/{repo}/code-scanning/alerts?state=open&per_page=30", token=token)
        if status == 200 and isinstance(payload, list):
            api_status = "api_ok"
            for alert in payload:
                num = int(alert.get("number") or 0)
                rule_id = str(((alert.get("rule") or {}).get("id")) or "")
                if (repo == _PRIMARY_BACKEND_REPO and num in {107, 108, 109, 110}) or "metarang-auth" in rule_id.lower():
                    alerts_out.append(classify_code_scanning_alert(alert, repo))
        elif status in {403, 404}:
            api_status = f"api_http_{status}_fallback"
    return {"repo": repo, "api_status": api_status, "alerts": alerts_out}


def correlate_rca_blueprint(
    candidate: dict[str, Any],
    *,
    token: str | None = None,
    registry_path: Path | None = None,
    edges_path: Path = EDGES_LOCAL_PATH,
    snapshots_dir: Path = CODE_GRAPH_LOCAL_DIR,
    allow_network: bool = True,
) -> dict[str, Any]:
    """Build complete upstream-first RCA Blueprint with LOCKSTEP & GOV-STAGE-11 gates."""
    gh_token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    reg_by_name = {r["name"]: r for r in load_active_repo_registry(registry_path or (HUB_ROOT / "schema" / "repo-registry.json"))}
    edges = load_topology_edges(edges_path, allow_network=allow_network)

    issue = candidate["issue"]
    reported_repo = issue["repo"]
    clusters = candidate.get("symptom_clusters") or []

    outbound = {
        e["target"] for e in edges
        if e.get("source") == reported_repo and e.get("target") in reg_by_name and e.get("target") not in EXCLUDED_RUNTIME_UPSTREAMS
    }
    downstream = sorted({
        e["source"] for e in edges
        if e.get("target") == reported_repo and e.get("source") in reg_by_name and e.get("source") not in EXCLUDED_RUNTIME_UPSTREAMS
    })
    if reported_repo.endswith("-web") and f"{reported_repo[:-4]}-api" in reg_by_name:
        outbound.add(f"{reported_repo[:-4]}-api")
    for rec in candidate.get("recurrences") or []:
        if rec.get("repo") in reg_by_name and rec["repo"] != reported_repo:
            outbound.add(rec["repo"])
    if not edges and _PRIMARY_BACKEND_REPO in reg_by_name and reported_repo != _PRIMARY_BACKEND_REPO:
        if "auth_login_tunnel" in clusters or "calendar_event_media" in clusters:
            outbound.add(_PRIMARY_BACKEND_REPO)

    def _rank_upstream(slug: str) -> tuple[int, str]:
        if "auth_login_tunnel" in clusters:
            if _PRIMARY_BACKEND_REPO in slug:
                return (0, slug)
            if "sso" in slug:
                return (1, slug)
        if "calendar_event_media" in clusters and _PRIMARY_BACKEND_REPO in slug:
            return (0, slug)
        if "shop_3d_category" in clusters and reported_repo.endswith("-web") and slug == f"{reported_repo[:-4]}-api":
            return (0, slug)
        return (2, slug) if (slug.endswith("-api") or reg_by_name.get(slug, {}).get("layer") == "backend") else (5, slug)

    ranked = [(u, _rank_upstream(u)[0]) for u in sorted(outbound, key=_rank_upstream)]
    high_conf = [u for u, r in ranked if r <= 1][:2]
    primary_upstreams = high_conf or [u for u, r in ranked if r <= 2][:2]
    implicated_repos = primary_upstreams + ([reported_repo] if reported_repo not in primary_upstreams else [])

    symbols_by_repo = {
        s: load_code_graph_symbols(s, clusters, snapshots_dir=snapshots_dir, allow_network=allow_network)
        for s in implicated_repos
    }
    recent_commits = {s: fetch_recent_commits_21d(s, gh_token) for s in implicated_repos} if (allow_network and gh_token) else {}
    code_scanning = [
        inspect_code_scanning_alerts(s, gh_token, allow_network=allow_network)
        for s in implicated_repos
        if s == _PRIMARY_BACKEND_REPO or "auth_login_tunnel" in clusters
    ]

    dokploy_repos = [s for s in implicated_repos if bool((reg_by_name.get(s) or {}).get("dokploy_stage_enabled"))]
    safe_slug = re.sub(r"[^A-Z0-9-]+", "-", reported_repo.upper()).strip("-")
    return {
        "task_uid": f"MR-RCA-{safe_slug}-{issue['number']}",
        "lockstep_group_uid": f"LOCKSTEP-RCA-{safe_slug}-{issue['number']}",
        "reported_repo": reported_repo,
        "upstream_candidates": primary_upstreams,
        "downstream_consumers": downstream,
        "execution_order_upstream_first": implicated_repos,
        "boundary_decision": {
            "mode": "EXISTING_BOUNDARY",
            "new_repo_idea_rfc_needed": False,
            "rationale": f"Fault resides within existing registered repository boundaries ({', '.join(implicated_repos)}); no new repository via IDEA-RFC is required.",
        },
        "dokploy_stage_enabled_repos": dokploy_repos,
        "stage_first_plan": [
            {"milestone": "M1: staging + CI-05", "requirement": "Open DCO-signed PR(s) targeting `staging` (upstream-before-downstream) with regression test (`AUD-04`) and zero `CI-05` violations."},
            {"milestone": "M2: Dokploy Stage + k6 AUD-05", "requirement": "Verify Dokploy `staging` preview and attach `<!-- METARANG-STAGE-K6-EVIDENCE {...} -->` (`unexpected_403: 0`, `unexpected_5xx: 0`)."},
            {"milestone": "M3: main Promotion & Reporter Verification Reply", "requirement": "Merge official stage promotion PR (`staging -> main` / `promote/<TASK-UID> -> main`) and post bilingual verification reply."},
        ],
        "code_graph_symbols": symbols_by_repo,
        "recent_commits_21d": recent_commits,
        "code_scanning_evidence": code_scanning,
        "non_regression_guardrails": [
            "GOV-REGTEST-03 (`AUD-04`): Mandatory automated regression test covering the exact reported symptom.",
            "GOV-STAGE-11 (`TH-05`/`CI-05`/`AUD-05`): Target `staging` first on Dokploy repos; pass Auth Contract Gate & k6 evidence before `main` promotion.",
            "GOV-CONSUMER-05 (`LOCKSTEP`): Merge upstream backend fixes before downstream frontend adaptation.",
            "GOV-RCA-12 (`RCA-INV-04`): Keep reporter issue OPEN until `main` promotion & verification reply complete.",
        ],
    }
