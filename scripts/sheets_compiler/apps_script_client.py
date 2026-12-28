"""SAST-Clean 8-Scope Google Apps Script & Cloud Logging HTTPS Client (<= 105 LOC, Pure HTTPSConnection)."""
from __future__ import annotations

import hashlib
import http.client
import json
from pathlib import Path
from typing import Any
import urllib.parse

RUNTIME_OAUTH_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/script.external_request",
    "https://www.googleapis.com/auth/script.scriptapp",
    "https://www.googleapis.com/auth/userinfo.email",
]
ALLOWED_GOOGLE_HOSTS = ("oauth2.googleapis.com", "script.googleapis.com", "logging.googleapis.com", "www.googleapis.com")


def parse_apps_script_oauth(raw_json: str) -> dict[str, str]:
    doc = json.loads(raw_json) if (raw_json or "").strip() else {}
    sub = doc.get("installed") or doc.get("web") or {}
    return {
        "client_id": str(doc.get("client_id") or sub.get("client_id") or "").strip(),
        "client_secret": str(doc.get("client_secret") or sub.get("client_secret") or "").strip(),
        "refresh_token": str(doc.get("refresh_token") or sub.get("refresh_token") or "").strip(),
        "script_id": str(doc.get("script_id") or doc.get("scriptId") or "").strip(),
        "project_id": str(doc.get("gcp_project_id") or doc.get("project_id") or doc.get("quota_project_id") or sub.get("project_id") or "").strip(),
    }


def google_https_json(host: str, method: str, path: str, headers: dict[str, str], body: bytes | None = None, timeout: int = 25) -> tuple[int, dict[str, Any]]:
    if host not in ALLOWED_GOOGLE_HOSTS:
        raise ValueError("Disallowed Google API hostname")
    st = 503
    try:
        conn = http.client.HTTPSConnection(host, timeout=timeout)
        conn.request(method.upper(), path, body=body, headers=headers)
        resp = conn.getresponse(); raw = resp.read().decode("utf-8", errors="replace"); st = int(resp.status); conn.close()
        return st, (json.loads(raw) if raw.strip() else {})
    except json.JSONDecodeError:
        return st, {"error": {"status": "INVALID_JSON"}}
    except OSError as exc:
        return 503, {"error": {"status": "TRANSPORT_ERROR", "reason": type(exc).__name__}}


def exchange_oauth_refresh_token(cfg: dict[str, str]) -> tuple[int, str, list[str], str]:
    if not (cfg.get("client_id") and cfg.get("client_secret") and cfg.get("refresh_token")):
        return 400, "", [], "MISSING_OAUTH_FIELDS"
    form = urllib.parse.urlencode({"client_id": cfg["client_id"], "client_secret": cfg["client_secret"], "refresh_token": cfg["refresh_token"], "grant_type": "refresh_token"}).encode("utf-8")
    st, doc = google_https_json("oauth2.googleapis.com", "POST", "/token", {"Content-Type": "application/x-www-form-urlencoded"}, form)
    tok, scopes = str(doc.get("access_token") or "").strip(), [s for s in str(doc.get("scope") or "").split() if s]
    return st, tok, scopes, ("" if (st == 200 and tok) else str(doc.get("error") or f"HTTP_{st}"))


def build_apps_script_bundle(modules_dir: Path) -> tuple[list[dict[str, str]], str]:
    files = [{"name": "appsscript", "type": "JSON", "source": json.dumps({"timeZone": "UTC", "exceptionLogging": "STACKDRIVER", "runtimeVersion": "V8", "executionApi": {"access": "MYSELF"}, "oauthScopes": RUNTIME_OAUTH_SCOPES}, indent=2)}]
    files.extend({"name": p.stem, "type": "SERVER_JS", "source": p.read_text(encoding="utf-8")} for p in sorted(modules_dir.glob("*.gs")))
    return files, hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def resolve_or_create_bound_script(token: str, explicit_script_id: str, spreadsheet_id: str) -> tuple[str, str]:
    if explicit_script_id:
        return explicit_script_id, "CONFIGURED"
    q = urllib.parse.quote("mimeType='application/vnd.google-apps.script' and trashed=false")
    st, doc = google_https_json("www.googleapis.com", "GET", f"/drive/v3/files?q={q}&pageSize=20&fields=files(id,name)", {"Authorization": f"Bearer {token}"})
    for f in (doc.get("files") or []) if st == 200 else []:
        if "MetaRang" in str(f.get("name") or "") or "WORLD-OF-METARANG" in str(f.get("name") or ""):
            return str(f.get("id") or ""), "DISCOVERED_DRIVE"
    if spreadsheet_id:
        cst, cdoc = google_https_json("script.googleapis.com", "POST", "/v1/projects", {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, json.dumps({"title": "MetaRang 16-Tab Governance Bridge", "parentId": spreadsheet_id}).encode("utf-8"))
        return (str(cdoc["scriptId"]), "CREATED_BOUND") if (cst == 200 and cdoc.get("scriptId")) else ("", str(((cdoc.get("error") or {}).get("status")) or f"CREATE_HTTP_{cst}"))
    return "", "NO_SCRIPT_ID"


def push_and_run_bootstrap(script_id: str, token: str, files: list[dict[str, str]], params: list[str]) -> dict[str, Any]:
    hdrs = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=utf-8"}
    pst, pdoc = google_https_json("script.googleapis.com", "PUT", f"/v1/projects/{urllib.parse.quote(script_id)}/content", hdrs, json.dumps({"files": files}).encode("utf-8"))
    if pst != 200:
        return {"push_status": pst, "push_ok": False, "push_error": str((pdoc.get("error") or {}).get("status") or f"HTTP_{pst}"), "bootstrap_ok": False, "bootstrap_status": "SKIPPED_PUSH_FAILED"}
    rst, rdoc = google_https_json("script.googleapis.com", "POST", f"/v1/scripts/{urllib.parse.quote(script_id)}:run", hdrs, json.dumps({"function": "remoteBootstrapWaveMerge", "parameters": params, "devMode": True}).encode("utf-8"))
    has_err = (rst != 200) or ("error" in rdoc)
    err_code = str(((rdoc.get("error") or {}).get("status")) or ((rdoc.get("error") or {}).get("message") or "")[:80] or f"HTTP_{rst}") if has_err else "OK"
    res_obj = ((rdoc.get("response") or {}).get("result")) if not has_err else {}
    return {"push_status": pst, "push_ok": True, "bootstrap_http": rst, "bootstrap_ok": not has_err, "bootstrap_status": err_code, "trigger_installed": bool((res_obj or {}).get("triggerInstalled"))}


def fetch_gas_error_incidents(project_id: str, token: str) -> tuple[str, list[dict[str, str]]]:
    if not project_id:
        return "SKIPPED_NO_PROJECT_ID", []
    flt = 'resource.type="app_script_function" AND severity>=ERROR AND timestamp>="2026-12-27T08:05:00Z"'
    body = json.dumps({"resourceNames": [f"projects/{project_id}"], "filter": flt, "orderBy": "timestamp desc", "pageSize": 15}).encode("utf-8")
    hdrs = {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "X-Goog-User-Project": project_id}
    st, doc = google_https_json("logging.googleapis.com", "POST", "/v2/entries:list", hdrs, body)
    if st != 200:
        return str((doc.get("error") or {}).get("status") or f"HTTP_{st}"), []
    seen = {"GAS-ERR-" + hashlib.sha256(msg.encode("utf-8")).hexdigest()[:8].upper(): {"incident_id": "GAS-ERR-" + hashlib.sha256(msg.encode("utf-8")).hexdigest()[:8].upper(), "severity": "HIGH", "summary": msg} for ent in (doc.get("entries") or []) if (msg := str(ent.get("textPayload") or (ent.get("jsonPayload") or {}).get("message") or "").strip()[:140]) and "error code internal" not in msg.lower()}
    return "OK", sorted(seen.values(), key=lambda x: x["incident_id"])
