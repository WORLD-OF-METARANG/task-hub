#!/usr/bin/env python3
"""Google Search Console (sc-domain:metarang.com) RS256 OAuth2 Intake & Deduplicator (<= 140 LOC)."""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request
from typing import Any

GSC_SITE_URL = "sc-domain:metarang.com"
GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
MAX_URL_INSPECTIONS = 60


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def build_gsc_jwt(client_email: str, private_key_pem: str, now: int | None = None) -> str:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    ts = int(now if now is not None else time.time())
    hdr = _b64url(json.dumps({"alg": "RS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    claims = {"iss": client_email.strip(), "scope": GSC_SCOPE, "aud": OAUTH_TOKEN_URL, "iat": ts, "exp": ts + 3600}
    pld = _b64url(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{hdr}.{pld}".encode("ascii")
    pem = private_key_pem.replace("\\n", "\n").encode("utf-8")
    key = serialization.load_pem_private_key(pem, password=None)
    sig = key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return f"{hdr}.{pld}.{_b64url(sig)}"


def exchange_oauth_token(assertion: str) -> str:
    body = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": assertion,
    }).encode("utf-8")
    req = urllib.request.Request(OAUTH_TOKEN_URL, data=body, method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return str(json.loads(resp.read().decode("utf-8"))["access_token"])


def _gsc_request(url: str, access_token: str, method: str = "GET", payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def normalize_route_pattern(raw_url: str) -> str:
    parsed = urllib.parse.urlparse(str(raw_url or ""))
    path = re.sub(r"/\d+(?=/|$)", "/:id", parsed.path or "/")
    path = re.sub(r"/[0-9a-f]{8}-[0-9a-f-]{27}(?=/|$)", "/:uuid", path, flags=re.IGNORECASE)
    return path.rstrip("/") or "/"


def wrap_untrusted_url(url: str) -> str:
    safe = str(url or "").replace("</untrusted_telemetry_url>", "")
    return f"<untrusted_telemetry_url>{safe}</untrusted_telemetry_url>"


def deduplicate_clusters(urls: list[str], tasks_index_path: pathlib.Path | None = None) -> list[dict[str, Any]]:
    existing_blob = tasks_index_path.read_text(encoding="utf-8") if (tasks_index_path and tasks_index_path.is_file()) else ""
    clusters: dict[str, list[str]] = {}
    for u in urls:
        pat = normalize_route_pattern(u)
        clusters.setdefault(pat, []).append(wrap_untrusted_url(u))
    return [
        {"route_pattern": pat, "sample_count": len(items), "already_tracked": pat in existing_blob, "samples": items[:5]}
        for pat, items in sorted(clusters.items())
    ]


def run_gsc_intake(site_url: str, dry_run: bool = True, inspect_limit: int = 0) -> dict[str, Any]:
    email = os.environ.get("GSC_CLIENT_EMAIL", "").strip()
    pkey = os.environ.get("GSC_PRIVATE_KEY", "").strip()
    if not email or not pkey:
        raise RuntimeError("GSC_CLIENT_EMAIL and GSC_PRIVATE_KEY are required.")

    token = exchange_oauth_token(build_gsc_jwt(email, pkey))
    encoded = urllib.parse.quote(site_url, safe="")
    sitemaps_resp = _gsc_request(f"https://www.googleapis.com/webmasters/v3/sites/{encoded}/sitemaps", token)
    sitemaps = sitemaps_resp.get("sitemap") or []

    end_date = dt.date.today() - dt.timedelta(days=2)
    start_date = end_date - dt.timedelta(days=7)
    analytics_resp = _gsc_request(
        f"https://www.googleapis.com/webmasters/v3/sites/{encoded}/searchAnalytics/query",
        token, method="POST",
        payload={"startDate": start_date.isoformat(), "endDate": end_date.isoformat(), "dimensions": ["page"], "rowLimit": 25},
    )
    rows = analytics_resp.get("rows") or []
    sample_urls = [str(r["keys"][0]) for r in rows if r.get("keys")]

    inspected: list[dict[str, Any]] = []
    for u in sample_urls[: min(max(0, inspect_limit), MAX_URL_INSPECTIONS)]:
        res = _gsc_request(
            "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect",
            token, method="POST", payload={"inspectionUrl": u, "siteUrl": site_url},
        )
        verdict = res.get("inspectionResult", {}).get("indexStatusResult", {}).get("verdict", "UNKNOWN")
        inspected.append({"url": wrap_untrusted_url(u), "verdict": verdict})

    tasks_idx = pathlib.Path(__file__).resolve().parents[1] / "ledger" / "tasks-index.json"
    return {
        "site_url": site_url, "dry_run": dry_run, "oauth_handshake": "OK",
        "sitemaps_count": len(sitemaps), "sitemap_paths": [str(s.get("path") or "") for s in sitemaps[:10]],
        "search_analytics_rows": len(rows), "inspected_count": len(inspected),
        "route_clusters": deduplicate_clusters(sample_urls, tasks_idx)[:20],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="GSC sc-domain:metarang.com read-only intake.")
    parser.add_argument("--site", default=GSC_SITE_URL)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--inspect-limit", type=int, default=0)
    args = parser.parse_args(argv)
    print(json.dumps(run_gsc_intake(args.site, dry_run=args.dry_run, inspect_limit=args.inspect_limit), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
