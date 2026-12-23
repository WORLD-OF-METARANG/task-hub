#!/usr/bin/env python3
"""Live Stage HTTP SEO audit (GOV-STAGE-11), run on GitHub Actions runners (<= 140 LOC).

Follows redirects hop-by-hop (never auto-follow) and asserts: 0 loops, 0 multi-hop internal chains, and
0 redirects landing on 404/5xx. Network/DNS/TLS failures are reported verbatim, never fabricated.
"""
from __future__ import annotations

import argparse
import http.client
import json
import re
import socket
import ssl
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

UA = "MetaRang-Stage-HTTP-Audit/1.0 (+github-actions)"
CANON_RE = re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)', re.I)


def fetch_once(url: str, timeout: float = 15.0) -> dict[str, Any]:
    parts = urlsplit(url)
    conn_cls = http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
    conn = conn_cls(parts.netloc, timeout=timeout)
    try:
        conn.request("GET", (parts.path or "/") + (f"?{parts.query}" if parts.query else ""), headers={"User-Agent": UA, "Accept": "text/html,*/*"})
        resp = conn.getresponse()
        body = resp.read(200_000).decode("utf-8", "replace")
        return {"url": url, "status": resp.status, "location": resp.getheader("Location"), "x_robots_tag": resp.getheader("X-Robots-Tag"),
                "canonical": (CANON_RE.search(body) or [None, None])[1], "body": body}
    except (socket.gaierror, ssl.SSLError, TimeoutError, ConnectionError, OSError, http.client.HTTPException) as exc:
        kind = "dns" if isinstance(exc, socket.gaierror) else "tls" if isinstance(exc, ssl.SSLError) else "timeout" if isinstance(exc, TimeoutError) else "network"
        return {"url": url, "status": None, "error": {"type": kind, "exception": type(exc).__name__, "message": str(exc)[:200]}}
    finally:
        conn.close()


def probe(base: str, path: str, max_hops: int) -> dict[str, Any]:
    hops, seen, url = [], set(), base.rstrip("/") + path
    loop = False
    while True:
        r = fetch_once(url)
        hops.append({k: v for k, v in r.items() if k != "body"})
        if r.get("status") in (301, 302, 303, 307, 308) and r.get("location"):
            nxt = urljoin(url, r["location"])
            if nxt in seen or url == nxt:
                loop = True
                break
            seen.add(url)
            url = nxt
            if len(hops) > max_hops:
                break
            continue
        break
    first, last = hops[0], hops[-1]
    return {"url": base.rstrip("/") + path, "initial_status": first.get("status"), "location": first.get("location"), "hop_count": len(hops) - 1,
            "final_url": last["url"], "final_status": last.get("status"), "x_robots_tag": last.get("x_robots_tag"), "canonical": last.get("canonical"),
            "redirect_loop": loop, "error": next((h["error"] for h in hops if h.get("error")), None), "hops": hops, "_body": r.get("body", "")}


def check(res: dict[str, Any], exp: dict[str, Any]) -> list[str]:
    v: list[str] = []
    if res["error"]:
        return [f"network_error:{res['error']['type']}"]
    if res["redirect_loop"]:
        v.append("redirect_loop")
    if res["hop_count"] > exp.get("max_hops", 1):
        v.append(f"multi_hop_chain:{res['hop_count']}")
    if res["hop_count"] > 0 and (res["final_status"] == 404 or (res["final_status"] or 0) >= 500):
        v.append(f"redirect_to_{res['final_status']}")
    if "initial_status" in exp and res["initial_status"] not in exp["initial_status"]:
        v.append(f"initial_status:{res['initial_status']}")
    if "final_status" in exp and res["final_status"] not in exp["final_status"]:
        v.append(f"final_status:{res['final_status']}")
    if exp.get("final_not_error") and (res["final_status"] == 404 or (res["final_status"] or 0) >= 500):
        v.append(f"final_error:{res['final_status']}")
    if exp.get("x_robots_contains") and exp["x_robots_contains"] not in str(res["x_robots_tag"] or "").lower():
        v.append("missing_x_robots_tag")
    for needle in exp.get("body_contains", []):
        if needle not in res["_body"]:
            v.append(f"body_missing:{needle}")
    return v


def run(hub_root: Path, targets: list[str], probes_file: Path, url_overrides: dict[str, str]) -> dict[str, Any]:
    cfg = json.loads(probes_file.read_text(encoding="utf-8"))
    registry = {r["name"]: r for r in json.loads((hub_root / "schema/repo-registry.json").read_text(encoding="utf-8"))["repositories"]}
    report: dict[str, Any] = {"runner": "github-actions", "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "targets": {}}
    totals = {"total": 0, "failed": 0, "network_errors": 0, "redirect_loops": 0, "multi_hop_chains": 0, "redirect_to_404_5xx": 0}
    for name in targets:
        base = url_overrides.get(name) or registry[name]["stage_url"]
        plan = list(cfg["targets"].get(name, []))
        if name in cfg["per_locale_targets"]:
            plan += [{"label": f"{t['label']} [{loc}]", "path": t["path"].format(locale=loc), "expect": t["expect"]} for loc in cfg["locales"] for t in cfg["per_locale_templates"]]
        results = []
        for p in plan:
            res = probe(base, p["path"], cfg["max_hops"])
            viols = check(res, {k: v for k, v in p["expect"].items() if k != "any_status"})
            res.pop("_body", None)
            totals["total"] += 1
            totals["failed"] += bool(viols)
            totals["network_errors"] += bool(res["error"])
            totals["redirect_loops"] += "redirect_loop" in viols
            totals["multi_hop_chains"] += any(x.startswith("multi_hop_chain") for x in viols)
            totals["redirect_to_404_5xx"] += any(x.startswith("redirect_to_") for x in viols)
            results.append({"label": p["label"], "path": p["path"], "violations": viols, "ok": not viols, **res})
        report["targets"][name] = {"base_url": base, "probes": results}
    report["summary"], report["assertions_passed"] = totals, totals["failed"] == 0 and totals["total"] > 0
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hub-root", default=".")
    ap.add_argument("--targets", default="web-nextjs,core-microservices")
    ap.add_argument("--probes", default="schema/stage-http-probes.json")
    ap.add_argument("--out", default="stage-http-audit.json")
    args = ap.parse_args(argv)
    root = Path(args.hub_root)
    report = run(root, [t.strip() for t in args.targets.split(",") if t.strip()], root / args.probes, {})
    Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"summary": report["summary"], "assertions_passed": report["assertions_passed"]}))
    return 0 if report["assertions_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
