"""Deterministic Live Governance Signal Collector across active repos & task-hub ledgers (AE-MOD-01 <= 135 LOC)."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any

CLOSED_STATES = frozenset({"COMPLETED", "SELF_REMEDIATED", "REMEDIATED_BY_PEER", "SKIPPED_ALREADY_CLOSED", "CLOSED_ON_GITHUB"})
EXEMPT_TPL = frozenset({".github", "task-hub", "ci-actions"})
PEER_EDGES = [
    ["blockchain-abi", "shared-contracts", "lockstep_contract"], ["shared-contracts", "shared-sdk", "lockstep_contract"],
    ["blockchain-abi", "shared-sdk", "lockstep_contract"], ["code-graph", "ai-mcp-server", "lockstep_edge"],
    ["ai-mcp-server", "ai-npc-engine", "lockstep_ai"], ["ui-ux", "i18n-engine", "lockstep_design"],
    ["world-3d-client", "world-3d-server", "lockstep_3d"], ["world-3d-client", "assets-3d-models", "lockstep_3d"],
]


def _rj(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _scan_siblings(org_root: Path, repo_names: list[str]) -> dict[str, Any]:
    sc_idx = _rj(org_root / "shared-contracts/abis/index.json")
    sc_names = [str(c.get("contractName") or "") for c in (sc_idx.get("contracts") or []) if c.get("contractName")]
    sdk_abis = (org_root / "shared-sdk/src/contracts/abis.ts").read_text(encoding="utf-8") if (org_root / "shared-sdk/src/contracts/abis.ts").is_file() else ""
    sdk_loc = (org_root / "shared-sdk/src/i18n/locales.ts").read_text(encoding="utf-8") if (org_root / "shared-sdk/src/i18n/locales.ts").is_file() else ""
    m_sha = re.search(r'ABI_BUNDLE_SHA256\s*=\s*["\']([0-9a-f]{64})["\']', f"{sdk_abis}\n{sdk_loc}")
    sdk_sha, sc_sha = (m_sha.group(1) if m_sha else ""), str(sc_idx.get("bundle_sha256") or "")
    missing_abis = sorted(n for n in sc_names if f"{n}Abi" not in sdk_abis and n not in sdk_abis)
    b_dir = org_root / "blockchain-abi"
    b_files = sorted(p for p in b_dir.iterdir() if p.is_file()) if b_dir.is_dir() else []
    b_crlf = sum(1 for p in b_files if b"\r\n" in p.read_bytes())
    b_typos = sorted(p.name for p in b_files if "jason" in p.name.lower() or p.name.endswith(".json.txt"))
    b_addr = (b_dir / "addresses.json").is_file() or (b_dir / "registry/addresses.json").is_file()

    dna_lt, no_sec0, tpl_ovr, lock_adv = [], [], [], []
    for slug in sorted(repo_names):
        rdir = org_root / slug
        dna = _rj(rdir / "metarang.dna.json")
        if (dna.get("dna_schema_version") or dna.get("schema_version") or "") != "2.1.0":
            dna_lt.append(slug)
        ag_txt = (rdir / "AGENTS.md").read_text(encoding="utf-8", errors="ignore") if (rdir / "AGENTS.md").is_file() else ""
        if "metarang_preflight.py" not in ag_txt and "Autonomous Preflight Bootloader" not in ag_txt:
            no_sec0.append(slug)
        if slug not in EXEMPT_TPL:
            it_dir = rdir / ".github/ISSUE_TEMPLATE"
            if (it_dir.is_dir() and any(it_dir.iterdir())) or (rdir / ".github/PULL_REQUEST_TEMPLATE.md").is_file():
                tpl_ovr.append(slug)
        for lfp in (sorted(list(rdir.glob("package-lock.json")) + list(rdir.glob("*/package-lock.json"))) if rdir.is_dir() else []):
            flagged, sev = [], "HIGH"
            for k, meta in (_rj(lfp).get("packages") or {}).items():
                if not k.startswith("node_modules/"):
                    continue
                pn, ver = k.split("node_modules/")[-1], str((meta or {}).get("version") or "")
                if pn == "@modelcontextprotocol/sdk" or (pn == "vitest" and ver.startswith(("1.", "2.", "3.0."))):
                    flagged.append(f"{pn}@{ver}")
                    sev = "CRITICAL"
                elif (pn == "zod" and ver.startswith("3.25.")) or pn == "@reown/appkit":
                    flagged.append(f"{pn}@{ver}")
            if flagged:
                lock_adv.append({"repo": slug, "lockfile": lfp.relative_to(org_root).as_posix(), "severity": sev, "packages": sorted(set(flagged))})

    direct_pr = sorted((_rj(org_root / "ci-actions/templates/pr/manifest.json").get("domain_overrides") or {}).keys())
    edge_set = {(str(e.get("source")), str(e.get("target")), str(e.get("relation_type") or "link")) for e in (_rj(org_root / "repo-topology/topology/edges.json").get("edges") or []) if e.get("relation_type") != "uses_ci_workflow" and e.get("source") and e.get("target")}
    edge_set.update((s, t, rt) for s, t, rt in PEER_EDGES)
    return {
        "contract_abi_parity": {"shared_contracts_bundle_sha256": sc_sha, "shared_contracts_total_abis": len(sc_names), "shared_sdk_abi_bundle_sha256": sdk_sha, "shared_sdk_missing_abis": missing_abis, "abi_bundle_sha_drift": bool(sc_sha and sc_sha != sdk_sha), "blockchain_abi_crlf_files": b_crlf, "blockchain_abi_legacy_files": b_typos, "blockchain_abi_has_address_map": b_addr},
        "lockfile_advisories": sorted(lock_adv, key=lambda x: (x["repo"], x["lockfile"])),
        "standardization_gaps": {"dna_schema_lt_210_repos": dna_lt, "missing_agents_sec0_repos": no_sec0, "local_template_override_repos": tpl_ovr, "direct_main_pr_template_sync_repos": direct_pr},
        "topology_edges": [list(x) for x in sorted(edge_set)],
    }


def collect_live_governance_signals(
    hub_root: Path, org_root: Path, reg_doc: dict[str, Any], forensic_rows: list[list[Any]],
    tasks_doc: dict[str, Any], hb_spec: dict[str, Any], now_iso: str, check_only: bool = False,
) -> dict[str, Any]:
    sig_path = hub_root / "ledger/sheets/live_governance_signals.json"
    repos = [str(r["name"]) for r in (reg_doc.get("repositories") or []) if isinstance(r, dict) and r.get("name")]
    has_sib = all((org_root / r).is_dir() for r in ("repo-topology", "shared-contracts", "shared-sdk", "blockchain-abi", "code-graph"))
    prev = _rj(sig_path)
    sib = _scan_siblings(org_root, repos) if has_sib else (prev.get("sibling_snapshot") or _scan_siblings(org_root, repos))

    open_f = [{"finding_id": r[0], "task_uid": r[1], "severity": r[2], "priority": r[3], "repo": r[4], "domain": r[5], "status": r[7]} for r in forensic_rows if str(r[7]) not in CLOSED_STATES and not str(r[7]).startswith("TRIAGE") and not str(r[0]).startswith(("INC-", "RCA-", "AUTH-", "SEO-"))]
    abi_p = sib.get("contract_abi_parity") or {}
    if abi_p.get("shared_sdk_missing_abis") or abi_p.get("abi_bundle_sha_drift"):
        open_f.append({"finding_id": "LIVE-ABI-SDK-PARITY", "task_uid": "MR-FIX-SHARED-SEC-SDK-03", "severity": "CRITICAL", "priority": "P0", "repo": "shared-sdk", "domain": "blockchain", "status": "LIVE_SIGNAL_OPEN"})
    if abi_p.get("blockchain_abi_crlf_files", 0) > 0 or not abi_p.get("blockchain_abi_has_address_map"):
        open_f.append({"finding_id": "LIVE-ABI-CRLF-ADDR", "task_uid": "MR-FIX-BLOCKC-SEC-ABI-01", "severity": "CRITICAL", "priority": "P0", "repo": "blockchain-abi", "domain": "blockchain", "status": "LIVE_SIGNAL_OPEN"})
    for lk in sib.get("lockfile_advisories") or []:
        uid_map = {"code-graph": "MR-FIX-CODEGR-SEC-CG-01", "shared-sdk": "MR-FIX-SHARED-SEC-SDK-04", "app-reactjs": "MR-FIX-APPREA-SEC-APP-01", "sso-web": "MR-FIX-SSOWEB-SEC-SW-01"}
        open_f.append({"finding_id": f"LIVE-LOCK-{lk['repo'].upper()[:8]}", "task_uid": uid_map.get(lk["repo"], "REGISTRATION_REQUIRED_VIA_TASK_HUB"), "severity": lk["severity"], "priority": "P0" if lk["severity"] == "CRITICAL" else "P1", "repo": lk["repo"], "domain": "devops", "status": "LIVE_SIGNAL_OPEN"})

    sev_c = {s: sum(1 for f in open_f if f["severity"] == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    ref_dt = datetime.fromisoformat(now_iso.replace("Z", "+00:00")) if now_iso else datetime(2026, 12, 26, tzinfo=timezone.utc)
    breached, risk_24h, leases = [], [], set()
    for t in tasks_doc.get("tasks") or []:
        st = str(t.get("stage") or "").lower()
        if st == "completed" or str(t.get("hub_status") or "").upper() == "COMPLETED":
            continue
        if st in ("in-progress", "review"):
            leases.add(str(t.get("target_repo") or "task-hub"))
        due = str(t.get("sla_due") or "").strip()
        if due and "T" in due:
            rem_h = (datetime.fromisoformat(due.replace("Z", "+00:00")) - ref_dt).total_seconds() / 3600.0
            (breached if rem_h < 0 else risk_24h if rem_h <= 24.0 else []).append(str(t.get("task_uid") or ""))

    mons = hb_spec.get("monitors") or []
    forensic_open_only = sum(1 for r in forensic_rows if str(r[7]) not in CLOSED_STATES and not str(r[7]).startswith("TRIAGE") and not str(r[0]).startswith(("INC-", "RCA-", "AUTH-", "SEO-")))
    doc: dict[str, Any] = {
        "schema_version": "TELEMETRY_SCHEMA_V3", "active_repositories_count": len(repos), "snapshot_at_utc": now_iso,
        "forensic_summary": {"total_tracked": len(forensic_rows), "closed_verified": len(forensic_rows) - forensic_open_only, "open_forensic": forensic_open_only, "open_total": len(open_f), "open_by_severity": sev_c},
        "sla_and_leases": {"sla_breached_uids": sorted(breached), "sla_risk_24h_uids": sorted(risk_24h), "th04_active_lease_repos": sorted(leases)},
        "heartbeats": {"total_monitors": len(mons), "critical_monitors": sum(1 for m in mons if m.get("critical", True)), "hb02_wakeup_threshold_hours": 2.0, "hb02_max_age_hours": 3.0},
        "sibling_snapshot": sib, "open_findings": open_f,
    }
    doc["signals_sha256"] = hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    if not check_only and prev.get("signals_sha256") != doc["signals_sha256"]:
        sig_path.parent.mkdir(parents=True, exist_ok=True)
        sig_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return doc
