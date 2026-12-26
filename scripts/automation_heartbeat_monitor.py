#!/usr/bin/env python3
"""Central Scheduled-Automation Heartbeat Watchdog & HMAC-Signed Bale Alert (Q-194)."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HUB_ROOT = Path(__file__).resolve().parents[1]
BAD_CONCLUSIONS = frozenset({"failure", "timed_out", "startup_failure", "action_required"})
NL = chr(10)


ACTIVE_RUN_STATES = frozenset({"queued", "in_progress", "waiting", "requested", "pending"})
SHEETS_SYNC_WORKFLOWS = frozenset({"sync-master-google-sheet.yml"})


def sign_hmac_payload(raw_bytes: bytes, secret: str, ts: int | None = None) -> tuple[str, str]:
    ts_str = str(int(ts if ts is not None else time.time()))
    sig = hmac.new(secret.encode("utf-8"), f"{ts_str}.".encode("utf-8") + raw_bytes, hashlib.sha256).hexdigest()
    return ts_str, f"sha256={sig}"


def fetch_latest_workflow_runs(org: str, repo: str, workflow: str, token: str) -> list[dict[str, Any]]:
    url = f"https://api.github.com/repos/{org}/{repo}/actions/workflows/{workflow}/runs?per_page=5"
    hdrs = {"Accept": "application/vnd.github+json", "User-Agent": "MetaRang-Heartbeat-Watchdog/1.1"}
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=hdrs), timeout=20) as resp:
        return list((json.loads(resp.read().decode("utf-8")).get("workflow_runs")) or [])


def trigger_workflow_dispatch(org: str, repo: str, workflow: str, token: str, ref: str = "main") -> bool:
    if not token:
        return False
    url = f"https://api.github.com/repos/{org}/{repo}/actions/workflows/{workflow}/dispatches"
    req = urllib.request.Request(
        url,
        data=json.dumps({"ref": ref}).encode("utf-8"),
        method="POST",
        headers={"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "MetaRang-Heartbeat-Watchdog/1.1"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status in (200, 201, 202, 204)
    except Exception:
        return False


def auto_wakeup_stale_heartbeats(
    spec: dict[str, Any],
    runs_by_key: dict[str, list[dict[str, Any]]],
    token: str = "",
    now_dt: datetime | None = None,
    dispatch_fn: Any = None,
) -> list[str]:
    now = now_dt or datetime.now(timezone.utc)
    org = str(spec.get("organization") or "WORLD-OF-METARANG")
    dispatcher = dispatch_fn or trigger_workflow_dispatch
    woken: list[str] = []
    for mon in spec.get("monitors") or []:
        if not mon.get("critical", True):
            continue
        key = f"{mon['repo']}/{mon['workflow']}"
        runs = runs_by_key.get(key) or []
        if any(str(r.get("status") or "").lower() in ACTIVE_RUN_STATES for r in runs):
            continue
        done = [r for r in runs if str(r.get("status") or "").lower() == "completed"]
        threshold = float(mon.get("wakeup_age_hours") or (2.0 if float(mon.get("max_age_hours") or 3.0) <= 3.0 else float(mon.get("max_age_hours") or 8.0) * 0.65))
        need_wake = not done
        if done:
            ts_raw = str(done[0].get("updated_at") or done[0].get("created_at") or "")
            age_h = (now - datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))).total_seconds() / 3600.0 if ts_raw else 0.0
            need_wake = age_h >= threshold
        if need_wake and dispatcher(org, mon["repo"], mon["workflow"], token, "main"):
            woken.append(mon["id"])
    return woken


def evaluate_heartbeats(
    spec: dict[str, Any],
    runs_by_key: dict[str, list[dict[str, Any]]],
    now_dt: datetime | None = None,
    woken_ids: set[str] | None = None,
) -> dict[str, Any]:
    now = now_dt or datetime.now(timezone.utc)
    woken_set = woken_ids or set()
    results, degraded = [], []
    for mon in spec.get("monitors") or []:
        key = f"{mon['repo']}/{mon['workflow']}"
        runs = runs_by_key.get(key) or []
        has_active = any(str(r.get("status") or "").lower() in ACTIVE_RUN_STATES for r in runs)
        done = [r for r in runs if str(r.get("status") or "").lower() == "completed"]
        if not done:
            state, age_h, conc, run_url = ("AUTO_WAKEUP_DISPATCHED" if mon["id"] in woken_set or has_active else "NO_COMPLETED_RUNS"), None, "none", ""
        else:
            latest = done[0]
            conc = str(latest.get("conclusion") or "").lower()
            run_url = str(latest.get("html_url") or "")
            ts_raw = str(latest.get("updated_at") or latest.get("created_at") or "")
            age_h = round((now - datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))).total_seconds() / 3600.0, 2) if ts_raw else None
            max_h = float(mon.get("max_age_hours") or 24.0)
            if conc in BAD_CONCLUSIONS:
                state = "FAILED_LATEST_RUN"
            elif age_h is not None and age_h > max_h and mon["id"] not in woken_set and not has_active:
                state = "STALE_HEARTBEAT"
            else:
                state = "HEALTHY"
        rec = {
            "id": mon["id"], "repo": mon["repo"], "workflow": mon["workflow"],
            "critical": bool(mon.get("critical", True)), "max_age_hours": float(mon.get("max_age_hours") or 24.0),
            "age_hours": age_h, "latest_conclusion": conc, "state": state,
            "auto_wakeup_dispatched": mon["id"] in woken_set, "latest_run_url": run_url,
        }
        results.append(rec)
        if state in ("FAILED_LATEST_RUN", "STALE_HEARTBEAT") and rec["critical"]:
            degraded.append(rec)

    sheets_deg = [d for d in degraded if d["workflow"] in SHEETS_SYNC_WORKFLOWS]
    wf_deg = [d for d in degraded if d["workflow"] not in SHEETS_SYNC_WORKFLOWS]
    cls = "OK" if not degraded else ("SHEETS_AND_WORKFLOW_DEGRADED" if (sheets_deg and wf_deg) else ("SHEETS_TAB_SYNC_DEGRADED" if sheets_deg else "WORKFLOW_HEARTBEAT_DEGRADED"))
    return {
        "ok": len(degraded) == 0,
        "status": "OK" if not degraded else "DEGRADED",
        "alert_classification": cls,
        "source": "automation-heartbeat-watchdog",
        "checked_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bale_audit_group_id": spec.get("bale_audit_group_id", "6129972728"),
        "total_monitors": len(results),
        "healthy_count": sum(1 for r in results if r["state"] == "HEALTHY"),
        "degraded_count": len(degraded),
        "auto_woken_monitors": sorted(woken_set),
        "failed_tabs": [{"tab": f"{d['repo']}:{d['workflow']}", "code": d["state"], "error": d["latest_run_url"]} for d in sheets_deg],
        "degraded_workflows": [{"id": d["id"], "repo": d["repo"], "workflow": d["workflow"], "state": d["state"], "age_hours": d["age_hours"], "latest_run_url": d["latest_run_url"]} for d in wf_deg],
        "monitors": results,
    }


def dispatch_bale_alert(report: dict[str, Any]) -> dict[str, Any]:
    secret = os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
    if report.get("failed_tabs"):
        xp_url = os.environ.get("BALE_ROUTER_XP_WEBHOOK_URL", "").strip()
        health_url = os.environ.get("BALE_SHEETS_HEALTH_URL", "").strip() or (f"{xp_url.removesuffix('/api/xp-award')}/api/sheets-health" if xp_url else "")
        if not health_url or not secret:
            return {"sent": False, "channel": "sheets-health", "reason": "UNCONFIGURED"}
        raw = json.dumps(report, ensure_ascii=False).encode("utf-8")
        ts_str, sig = sign_hmac_payload(raw, secret)
        req = urllib.request.Request(health_url, data=raw, method="POST", headers={"Content-Type": "application/json", "X-MetaRang-Timestamp": ts_str, "X-MetaRang-Signature-256": sig, "User-Agent": "MetaRang-Heartbeat-Watchdog/1.1"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return {"sent": 200 <= resp.status < 300, "channel": "sheets-health", "http_status": resp.status}
        except urllib.error.HTTPError as exc:
            return {"sent": False, "channel": "sheets-health", "http_status": exc.code}

    ops_url = os.environ.get("BALE_WORKFLOW_OPS_ALERT_URL", "").strip()
    if not ops_url or not secret:
        return {"sent": False, "channel": "workflow-ops-infra", "classification": report.get("alert_classification", "WORKFLOW_HEARTBEAT_DEGRADED"), "sheets_health_suppressed": True}
    items = ", ".join(f"{w['id']}({w['repo']}/{w['workflow']}:{w['state']})" for w in (report.get("degraded_workflows") or []))
    ops_payload = {"audit_version": f"HEARTBEAT-{report.get('checked_at_utc', '')}", "classification": "WORKFLOW_HEARTBEAT_DEGRADED", "text": f"[WORKFLOW_HEARTBEAT_DEGRADED] Cron/Workflow Latency Alert (Google Sheets 10/10 Healthy): {items}"}
    raw = json.dumps(ops_payload, ensure_ascii=False).encode("utf-8")
    ts_str, sig = sign_hmac_payload(raw, secret)
    req = urllib.request.Request(ops_url, data=raw, method="POST", headers={"Content-Type": "application/json", "X-MetaRang-Timestamp": ts_str, "X-MetaRang-Signature-256": sig, "User-Agent": "MetaRang-Heartbeat-Watchdog/1.1"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {"sent": 200 <= resp.status < 300, "channel": "workflow-ops-infra", "http_status": resp.status, "sheets_health_suppressed": True}
    except urllib.error.HTTPError as exc:
        return {"sent": False, "channel": "workflow-ops-infra", "http_status": exc.code, "sheets_health_suppressed": True}


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit scheduled workflow heartbeats across WORLD-OF-METARANG.")
    ap.add_argument("--spec", default=str(HUB_ROOT / "schema" / "automation-heartbeats.json"))
    ap.add_argument("--out", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--fail-on-degraded", action="store_true")
    args = ap.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    runs_map: dict[str, list[dict[str, Any]]] = {}
    woken: list[str] = []
    if not args.dry_run:
        for mon in spec.get("monitors") or []:
            try:
                runs_map[f"{mon['repo']}/{mon['workflow']}"] = fetch_latest_workflow_runs(spec["organization"], mon["repo"], mon["workflow"], token)
            except Exception:
                runs_map[f"{mon['repo']}/{mon['workflow']}"] = []
        woken = auto_wakeup_stale_heartbeats(spec, runs_map, token=token)
    report = evaluate_heartbeats(spec, runs_map, woken_ids=set(woken))
    if not report["ok"] and not args.dry_run:
        report["bale_alert"] = dispatch_bale_alert(report)
    if args.out:
        Path(args.out).write_bytes((json.dumps(report, indent=2, ensure_ascii=False) + NL).encode("utf-8"))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if (args.fail_on_degraded and not report["ok"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
