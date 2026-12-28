#!/usr/bin/env python3
"""Reconciles closed forensic bug issues across verified ledgers & GitHub GraphQL without mutating dispatch checkpoints."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
ORG_NAME = "WORLD-OF-METARANG"
NL = chr(10)


def fetch_github_closed_sub_issues(dispatched: dict[str, dict[str, Any]]) -> dict[str, str]:
    by_repo: dict[str, list[tuple[str, int]]] = {}
    for uid, rec in dispatched.items():
        if str(rec.get("github_issue_state") or "").upper() == "CLOSED":
            continue
        if str(rec.get("status") or "").upper() == "SKIPPED_ALREADY_CLOSED":
            continue
        repo = str(rec.get("target_repo") or "").strip()
        num = int(rec.get("sub_issue_number") or 0)
        if repo and num > 0 and re.match(r"^[A-Za-z0-9._-]+$", repo):
            by_repo.setdefault(repo, []).append((uid, num))

    closed_uids: dict[str, str] = {}
    repo_items = list(by_repo.items())
    for idx in range(0, len(repo_items), 15):
        chunk = repo_items[idx : idx + 15]
        alias_map: dict[tuple[str, str], str] = {}
        q_parts: list[str] = ["query {"]
        for r_i, (repo, pairs) in enumerate(chunk):
            r_alias = f"r{r_i}"
            i_parts = []
            for uid, num in pairs:
                i_alias = f"i{num}"
                alias_map[(r_alias, i_alias)] = uid
                i_parts.append(f"{i_alias}: issue(number: {num}) {{ state closedAt }}")
            q_parts.append(f'  {r_alias}: repository(owner: "{ORG_NAME}", name: "{repo}") {{ {" ".join(i_parts)} }}')
        q_parts.append("}")
        proc = subprocess.run(
            ["gh", "api", "graphql", "-f", f"query={NL.join(q_parts)}"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45,
        )
        if proc.returncode != 0:
            continue
        data = (json.loads(proc.stdout or "{}").get("data")) or {}
        for (r_alias, i_alias), uid in alias_map.items():
            node = ((data.get(r_alias) or {}).get(i_alias)) or {}
            if str(node.get("state") or "").upper() == "CLOSED":
                closed_uids[uid] = str(node.get("closedAt") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return closed_uids


def reconcile_closures(
    hub_root: Path = HUB_ROOT,
    live_github: bool = False,
    gh_closed_override: dict[str, str] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    disp_path = hub_root / "ledger" / "forensic-bug-dispatch-state.json"
    ti_path = hub_root / "ledger" / "tasks-index.json"
    vc_path = hub_root / "ledger" / "verified-completions.json"
    acc_path = hub_root / "ledger" / "accountability-log.json"

    disp_doc = json.loads(disp_path.read_text(encoding="utf-8")) if disp_path.is_file() else {"dispatched": {}}
    ti_doc = json.loads(ti_path.read_text(encoding="utf-8")) if ti_path.is_file() else {"tasks": []}
    vc_doc = json.loads(vc_path.read_text(encoding="utf-8")) if vc_path.is_file() else {"completions": []}
    acc_doc = json.loads(acc_path.read_text(encoding="utf-8")) if acc_path.is_file() else {"records": []}

    dispatched = disp_doc.setdefault("dispatched", {})
    gov_dispatched = disp_doc.setdefault("gov_bug_intake_dispatched", {})
    combined_dispatched = {**dispatched, **gov_dispatched}
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    ledger_done: dict[str, str] = {}
    for c in vc_doc.get("completions") or []:
        u = str(c.get("task_uid") or "").strip().upper()
        if u:
            ledger_done[u] = str(c.get("completed_at") or c.get("merged_at") or now_iso)
    for rec in acc_doc.get("records") or []:
        u = str(rec.get("task_uid") or "").strip().upper()
        if u and str(rec.get("remediation_status") or "").strip().upper() in ("SELF_REMEDIATED", "REMEDIATED_BY_PEER"):
            ledger_done.setdefault(u, now_iso)

    gh_closed = gh_closed_override if gh_closed_override is not None else (fetch_github_closed_sub_issues(combined_dispatched) if live_github else {})
    for u, dt in gh_closed.items():
        ledger_done.setdefault(u.upper(), dt)

    updated_dispatch: list[str] = []
    for store in (dispatched, gov_dispatched):
        for uid, rec in store.items():
            if uid.upper() in ledger_done and str(rec.get("github_issue_state") or "").upper() != "CLOSED":
                rec["github_issue_state"] = "CLOSED"
                rec["reconciled_closed_at"] = ledger_done[uid.upper()]
                updated_dispatch.append(uid)

    updated_tasks: list[str] = []
    for t in ti_doc.get("tasks") or []:
        uid = str(t.get("task_uid") or "").strip()
        if uid.upper() in ledger_done and str(t.get("stage") or "").lower() != "completed":
            t["stage"] = "completed"
            if "hub_status" in t:
                t["hub_status"] = "COMPLETED"
            updated_tasks.append(uid)

    if not dry_run:
        if updated_dispatch:
            disp_path.write_bytes((json.dumps(disp_doc, indent=2, ensure_ascii=False) + NL).encode("utf-8"))
        if updated_tasks:
            ti_doc["updated_at"] = now_iso
            ti_path.write_bytes((json.dumps(ti_doc, indent=2, ensure_ascii=False) + NL).encode("utf-8"))

    return {
        "ok": True,
        "live_github": live_github,
        "github_closed_found": len(gh_closed),
        "updated_dispatch_count": len(updated_dispatch),
        "updated_tasks_count": len(updated_tasks),
        "updated_dispatch_uids": sorted(updated_dispatch),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Reconcile closed forensic bugs into dispatch state and tasks-index.")
    ap.add_argument("--live-github", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    res = reconcile_closures(HUB_ROOT, live_github=bool(args.live_github and not args.offline), dry_run=args.dry_run)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
