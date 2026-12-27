#!/usr/bin/env python3
"""GSC (sc-domain:metarang.com) RS256 OAuth2 Intake & BOT-1001 Batch Issue RCA Executor (<= 138 LOC)."""
from __future__ import annotations

import argparse, base64, datetime as dt, json, os, pathlib, re, time, urllib.parse, urllib.request
from typing import Any

GSC_SITE_URL = "sc-domain:metarang.com"
GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
GITHUB_API = "https://api.github.com"
MAX_URL_INSPECTIONS = 60


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _sign_rs256_jwt(claims: dict[str, Any], private_key_pem: str) -> str:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    hdr = _b64url(json.dumps({"alg": "RS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    pld = _b64url(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    key = serialization.load_pem_private_key(private_key_pem.replace("\\n", "\n").encode("utf-8"), password=None)
    return f"{hdr}.{pld}.{_b64url(key.sign(f'{hdr}.{pld}'.encode('ascii'), padding.PKCS1v15(), hashes.SHA256()))}"


def build_gsc_jwt(client_email: str, private_key_pem: str, now: int | None = None) -> str:
    ts = int(now if now is not None else time.time())
    return _sign_rs256_jwt({"iss": client_email.strip(), "scope": GSC_SCOPE, "aud": OAUTH_TOKEN_URL, "iat": ts, "exp": ts + 3600}, private_key_pem)


def exchange_oauth_token(assertion: str) -> str:
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": assertion}).encode("utf-8")
    req = urllib.request.Request(OAUTH_TOKEN_URL, data=body, method="POST", headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return str(json.loads(resp.read().decode("utf-8"))["access_token"])


def _json_req(url: str, bearer: str, method: str = "GET", payload: dict[str, Any] | None = None, gh: bool = False) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    hdrs = {"Authorization": f"Bearer {bearer}", "Accept": "application/vnd.github+json" if gh else "application/json", "User-Agent": "WORLD-OF-METARANG-BOT-1001"}
    if data is not None: hdrs["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=hdrs), timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def normalize_route_pattern(raw_url: str) -> str:
    path = re.sub(r"/\d+(?=/|$)", "/:id", urllib.parse.urlparse(str(raw_url or "")).path or "/")
    return re.sub(r"/[0-9a-f]{8}-[0-9a-f-]{27}(?=/|$)", "/:uuid", path, flags=re.IGNORECASE).rstrip("/") or "/"


def wrap_untrusted_url(url: str) -> str:
    return f"<untrusted_telemetry_url>{str(url or '').replace('</untrusted_telemetry_url>', '')}</untrusted_telemetry_url>"


def deduplicate_clusters(urls: list[str], tasks_index_path: pathlib.Path | None = None) -> list[dict[str, Any]]:
    blob = tasks_index_path.read_text(encoding="utf-8") if (tasks_index_path and tasks_index_path.is_file()) else ""
    clusters: dict[str, list[str]] = {}
    for u in urls: clusters.setdefault(normalize_route_pattern(u), []).append(wrap_untrusted_url(u))
    return [{"route_pattern": p, "sample_count": len(v), "already_tracked": p in blob, "samples": v[:5]} for p, v in sorted(clusters.items())]


def run_gsc_intake(site_url: str, dry_run: bool = True, inspect_limit: int = 0) -> dict[str, Any]:
    email, pkey = os.environ.get("GSC_CLIENT_EMAIL", "").strip(), os.environ.get("GSC_PRIVATE_KEY", "").strip()
    if not email or not pkey: raise RuntimeError("GSC_CLIENT_EMAIL and GSC_PRIVATE_KEY are required.")
    tok, enc = exchange_oauth_token(build_gsc_jwt(email, pkey)), urllib.parse.quote(site_url, safe="")
    sitemaps = (_json_req(f"https://www.googleapis.com/webmasters/v3/sites/{enc}/sitemaps", tok).get("sitemap") or [])
    end_d = dt.date.today() - dt.timedelta(days=2)
    rows = (_json_req(f"https://www.googleapis.com/webmasters/v3/sites/{enc}/searchAnalytics/query", tok, "POST", {"startDate": (end_d - dt.timedelta(days=7)).isoformat(), "endDate": end_d.isoformat(), "dimensions": ["page"], "rowLimit": 25}).get("rows") or [])
    urls = [str(r["keys"][0]) for r in rows if r.get("keys")]
    insp = [{"url": wrap_untrusted_url(u), "verdict": _json_req("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect", tok, "POST", {"inspectionUrl": u, "siteUrl": site_url}).get("inspectionResult", {}).get("indexStatusResult", {}).get("verdict", "UNKNOWN")} for u in urls[: min(max(0, inspect_limit), MAX_URL_INSPECTIONS)]]
    t_idx = pathlib.Path(__file__).resolve().parents[1] / "ledger" / "tasks-index.json"
    return {"site_url": site_url, "dry_run": dry_run, "oauth_handshake": "OK", "sitemaps_count": len(sitemaps), "sitemap_paths": [str(s.get("path") or "") for s in sitemaps[:10]], "search_analytics_rows": len(rows), "inspected_count": len(insp), "route_clusters": deduplicate_clusters(urls, t_idx)[:20]}


def mint_bot1001_org_token(repos: list[str], org: str = "WORLD-OF-METARANG") -> str:
    if str(os.environ.get("AUTONOMY_KILL_SWITCH", "false")).strip().lower() == "true": raise RuntimeError("AUTONOMY_KILL_SWITCH active")
    app_id, pkey = os.environ.get("BOT_1001_APP_ID", "").strip(), os.environ.get("BOT_1001_APP_PRIVATE_KEY", "").strip()
    if not app_id or not pkey: raise RuntimeError("BOT_1001_APP_ID and BOT_1001_APP_PRIVATE_KEY required")
    ts = int(time.time())
    jwt_tok = _sign_rs256_jwt({"iat": ts - 60, "exp": ts + 540, "iss": app_id}, pkey)
    inst_id = int(_json_req(f"{GITHUB_API}/orgs/{org}/installation", jwt_tok, gh=True)["id"])
    tok = str(_json_req(f"{GITHUB_API}/app/installations/{inst_id}/access_tokens", jwt_tok, "POST", {"repositories": sorted(set(repos))}, gh=True)["token"])
    print(f"::add-mask::{tok}")
    return tok


def post_batch_issue_rca(blueprints_path: pathlib.Path, token: str = "", org: str = "WORLD-OF-METARANG", req_fn=None) -> dict[str, Any]:
    doc = json.loads(blueprints_path.read_text(encoding="utf-8"))
    items = list(doc.get("blueprints") or [])
    call = req_fn or (lambda u, t, m="GET", p=None: _json_req(u, t, m, p, gh=True))
    tok = token or mint_bot1001_org_token([str(x["issue_repo"]) for x in items if x.get("issue_repo")], org=org)
    posted, skipped = [], []
    for bp in items:
        rp, num, marker, body = str(bp["issue_repo"]), int(bp["issue_number"]), str(bp["marker"]), str(bp["comment_markdown"])
        existing = call(f"{GITHUB_API}/repos/{org}/{rp}/issues/{num}/comments?per_page=100", tok) or []
        hit = next((c for c in existing if marker in str(c.get("body") or "")), None)
        if hit:
            skipped.append({"finding_id": bp["finding_id"], "repo": rp, "issue": num, "comment_id": hit.get("id"), "url": hit.get("html_url")})
        else:
            res = call(f"{GITHUB_API}/repos/{org}/{rp}/issues/{num}/comments", tok, "POST", {"body": body if marker in body else f"{marker}\n{body}"})
            posted.append({"finding_id": bp["finding_id"], "repo": rp, "issue": num, "comment_id": res.get("id"), "url": res.get("html_url")})
            if req_fn is None: time.sleep(0.6)
    return {"ok": True, "action_mode": "post_batch_issue_rca", "total": len(items), "posted_count": len(posted), "skipped_count": len(skipped), "posted": posted, "skipped": skipped}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="GSC intake & BOT-1001 batch RCA executor.")
    ap.add_argument("--site", default=GSC_SITE_URL); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--inspect-limit", type=int, default=0)
    ap.add_argument("--action-mode", default=""); ap.add_argument("--blueprints", default="ledger/bot1001-rca-blueprints.json")
    args = ap.parse_args(argv)
    if args.action_mode == "post_batch_issue_rca":
        bp_p = pathlib.Path(args.blueprints) if pathlib.Path(args.blueprints).is_absolute() else (pathlib.Path(__file__).resolve().parents[1] / args.blueprints)
        print(json.dumps(post_batch_issue_rca(bp_p), indent=2, ensure_ascii=False))
        return 0
    print(json.dumps(run_gsc_intake(args.site, dry_run=args.dry_run, inspect_limit=args.inspect_limit), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
