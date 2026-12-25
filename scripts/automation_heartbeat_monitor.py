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


def sign_hmac_payload(raw_bytes: bytes, secret: str, ts: int | None = None) -> tuple[str, str]:
    ts_str = str(int(ts if ts is not None else time.time()))
    sig = hmac.new(secret.encode("utf-8"), f"{ts_str}.".encode("utf-8") + raw_bytes, hashlib.sha256).hexdigest()
    return ts_str, f"sha256={sig}"


def fetch_latest_workflow_runs(org: str, repo: str, workflow: str, token: str) -> list[dict[str, Any]]:
    url = f"https://api.github.com/repos/{org}/{repo}/actions/workflows/{workflow}/runs?per_page=3"
    hdrs = {"Accept": "application/vnd.github+json", "User-Agent": "MetaRang-Heartbeat-Watchdog/1.0"}
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=hdrs), timeout=20) as resp:
        return list((json.loads(resp.read().decode("utf-8")).get("workflow_runs")) or [])


def evaluate_heartbeats(
    spec: dict[str, Any],
    runs_by_key: dict[str, list[dict[str, Any]]],
    now_dt: datetime | None = None,
) -> dict[str, Any]:
    now = now_dt or datetime.now(timezone.utc)
    results, degraded = [], []
    for mon in spec.get("monitors") or []:
        key = f"{mon['repo']}/{mon['workflow']}"
        done = [r for r in (runs_by_key.get(key) or []) if str(r.get("status") or "").lower() == "completed"]
        if not done:
            state, age_h, conc, run_url = "NO_COMPLETED_RUNS", None, "none", ""
        else:
            latest = done[0]
            conc = str(latest.get("conclusion") or "").lower()
            run_url = str(latest.get("html_url") or "")
            ts_raw = str(latest.get("updated_at") or latest.get("created_at") or "")
            age_h = round((now - datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))).total_seconds() / 3600.0, 2) if ts_raw else None
            max_h = float(mon.get("max_age_hours") or 24.0)
            state = "FAILED_LATEST_RUN" if conc in BAD_CONCLUSIONS else ("STALE_HEARTBEAT" if (age_h is not None and age_h > max_h) else "HEALTHY")
        rec = {
            "id": mon["id"], "repo": mon["repo"], "workflow": mon["workflow"],
            "critical": bool(mon.get("critical", True)), "max_age_hours": float(mon.get("max_age_hours") or 24.0),
            "age_hours": age_h, "latest_conclusion": conc, "state": state, "latest_run_url": run_url,
        }
        results.append(rec)
        if state in ("FAILED_LATEST_RUN", "STALE_HEARTBEAT") and rec["critical"]:
            degraded.append(rec)
    return {
        "ok": len(degraded) == 0,
        "status": "OK" if not degraded else "DEGRADED",
        "source": "automation-heartbeat-watchdog",
        "checked_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bale_audit_group_id": spec.get("bale_audit_group_id", "6129972728"),
        "total_monitors": len(results),
        "healthy_count": sum(1 for r in results if r["state"] == "HEALTHY"),
        "degraded_count": len(degraded),
        "failed_tabs": [{"tab": f"{d['repo']}:{d['workflow']}", "code": d["state"], "error": d["latest_run_url"]} for d in degraded],
        "monitors": results,
    }


def dispatch_bale_alert(report: dict[str, Any]) -> dict[str, Any]:
    xp_url = os.environ.get("BALE_ROUTER_XP_WEBHOOK_URL", "").strip()
    health_url = os.environ.get("BALE_SHEETS_HEALTH_URL", "").strip() or (
        f"{xp_url.removesuffix('/api/xp-award')}/api/sheets-health" if xp_url else ""
    )
    secret = os.environ.get("XP_AWARD_HMAC_SECRET", "").strip()
    if not health_url or not secret:
        return {"sent": False, "reason": "UNCONFIGURED"}
    raw = json.dumps(report, ensure_ascii=False).encode("utf-8")
    ts_str, sig = sign_hmac_payload(raw, secret)
    req = urllib.request.Request(
        health_url, data=raw, method="POST",
        headers={"Content-Type": "application/json", "X-MetaRang-Timestamp": ts_str, "X-MetaRang-Signature-256": sig, "User-Agent": "MetaRang-Heartbeat-Watchdog/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {"sent": 200 <= resp.status < 300, "http_status": resp.status}
    except urllib.error.HTTPError as exc:
        return {"sent": False, "http_status": exc.code}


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
    if not args.dry_run:
        for mon in spec.get("monitors") or []:
            try:
                runs_map[f"{mon['repo']}/{mon['workflow']}"] = fetch_latest_workflow_runs(spec["organization"], mon["repo"], mon["workflow"], token)
            except Exception:
                runs_map[f"{mon['repo']}/{mon['workflow']}"] = []
    report = evaluate_heartbeats(spec, runs_map)
    if not report["ok"] and not args.dry_run:
        report["bale_alert"] = dispatch_bale_alert(report)
    if args.out:
        Path(args.out).write_bytes((json.dumps(report, indent=2, ensure_ascii=False) + NL).encode("utf-8"))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if (args.fail_on_degraded and not report["ok"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
