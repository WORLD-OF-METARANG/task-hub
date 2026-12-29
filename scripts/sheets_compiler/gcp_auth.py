"""Zero-dependency GCP Service Account RS256 OAuth2 & Google Sheets API v4 REST client."""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

SHEETS_SCOPE = "https://www.googleapis.com/auth/spreadsheets"
SHEETS_API_BASE = "https://sheets.googleapis.com/v4/spreadsheets"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def extract_spreadsheet_id(public_url_or_id: str) -> str:
    raw = str(public_url_or_id or "").strip()
    m = re.search(r"/spreadsheets/d/([a-zA-Z0-9_-]{15,})", raw)
    if m:
        return m.group(1)
    if re.match(r"^[a-zA-Z0-9_-]{20,}$", raw):
        return raw
    raise ValueError("Unable to extract Google Spreadsheet ID from MASTER_SHEET_PUBLIC_URL.")


def build_public_tab_url(public_url: str, sheet_id: int) -> str:
    clean = re.sub(r"([#&?])gid=\d+", "", str(public_url or "").strip()).rstrip("&#")
    sep = "&" if "?" in clean else "?"
    return f"{clean}{sep}gid={int(sheet_id)}#gid={int(sheet_id)}"


def mint_service_account_token(sa_key: dict[str, Any]) -> str:
    client_email = str(sa_key.get("client_email") or "").strip()
    private_key = str(sa_key.get("private_key") or "").strip()
    token_uri = str(sa_key.get("token_uri") or "https://oauth2.googleapis.com/token").strip()
    if not client_email or not private_key:
        raise ValueError("GCP_SHEETS_SA_KEY_JSON missing client_email or private_key.")

    now = int(time.time())
    header = _b64url(json.dumps({"alg": "RS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    claims = _b64url(json.dumps({
        "iss": client_email,
        "scope": SHEETS_SCOPE,
        "aud": token_uri,
        "iat": now,
        "exp": now + 3600,
    }, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header}.{claims}".encode("ascii")

    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False, encoding="utf-8") as tf:
        tf.write(private_key)
        pem_path = tf.name
    try:
        proc = subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", pem_path],
            input=signing_input,
            capture_output=True,
            check=True,
        )
        sig = _b64url(proc.stdout)
    finally:
        try:
            os.unlink(pem_path)
        except OSError:
            pass

    assertion = f"{header}.{claims}.{sig}"
    form = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": assertion,
    }).encode("utf-8")
    req = urllib.request.Request(
        token_uri,
        data=form,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    token = str(data.get("access_token") or "")
    if not token:
        raise RuntimeError("OAuth2 token exchange succeeded without access_token.")
    return token


RETRYABLE_HTTP_CODES = frozenset({429, 500, 502, 503, 504})


def sheets_api_request(
    method: str,
    spreadsheet_id: str,
    suffix: str,
    access_token: str,
    payload: dict[str, Any] | None = None,
    timeout: int = 60,
    max_attempts: int = 6,
) -> tuple[int, dict[str, Any]]:
    url = f"{SHEETS_API_BASE}/{spreadsheet_id}{suffix}"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }
    if data is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    for attempt in range(1, max(1, max_attempts) + 1):
        req = urllib.request.Request(url, data=data, method=method.upper(), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, (json.loads(raw) if raw.strip() else {})
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = {"error": {"message": raw[:400]}}
            if err.code in RETRYABLE_HTTP_CODES and attempt < max_attempts:
                ra = (err.headers.get("Retry-After") if err.headers else None) or ""
                base_wait = min(5 * attempt, 25) if err.code == 429 else min(2 ** (attempt - 1), 8)
                delay = min(int(ra), 25) if ra.isdigit() else base_wait
                time.sleep(delay)
                continue
            return err.code, parsed
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if attempt < max_attempts:
                time.sleep(min(2 ** (attempt - 1), 8))
                continue
            return 503, {"error": {"message": f"Transient transport failure after {attempt} attempts: {exc}"}}
    return 503, {"error": {"message": "Exhausted retry budget"}}


_A1_RANGE_RE = re.compile(r"^([A-Z]+)(\d+):([A-Z]+)(\d*)$", re.IGNORECASE)


def _col_index(letters: str) -> int:
    idx = 0
    for ch in letters.upper():
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def parse_a1_unprotected_range(a1: str, sheet_id: int, max_rows: int = 10000) -> dict[str, int] | None:
    m = _A1_RANGE_RE.match((a1 or "").strip())
    if not m:
        return None
    return {
        "sheetId": int(sheet_id),
        "startRowIndex": max(0, int(m.group(2)) - 1),
        "endRowIndex": int(m.group(4)) if m.group(4) else max_rows,
        "startColumnIndex": _col_index(m.group(1)),
        "endColumnIndex": _col_index(m.group(3)) + 1,
    }


def build_protection_request(tab_spec: dict[str, Any], sheet_id: int, editors: list[str], max_rows: int = 10000) -> dict[str, Any]:
    protected: dict[str, Any] = {
        "range": {"sheetId": int(sheet_id)},
        "description": f"WORLD-OF-METARANG Dual-Whitelist Lock [{tab_spec['sheet_name']}]",
        "warningOnly": False,
        "editors": {"users": [e for e in editors if e]},
    }
    if tab_spec.get("protection_mode") == "SOCIAL_6COL_EXCEPTION" and tab_spec.get("unprotected_a1"):
        unprot = parse_a1_unprotected_range(str(tab_spec["unprotected_a1"]), sheet_id, max_rows=max_rows)
        if unprot:
            protected["unprotectedRanges"] = [unprot]
    return {"addProtectedRange": {"protectedRange": protected}}


def build_validation_expansion_requests(
    tab_spec: dict[str, Any],
    sheet_id: int,
    headers: list[str],
    row_count: int,
    active_repo_slugs: list[str],
) -> list[dict[str, Any]]:
    expand_cols = tab_spec.get("expand_validation_cols") or []
    if not expand_cols or not active_repo_slugs:
        return []
    reqs: list[dict[str, Any]] = []
    values = [{"userEnteredValue": slug} for slug in active_repo_slugs]
    end_row = max(row_count + 50, 500)
    for col_name in expand_cols:
        if col_name not in headers:
            continue
        col_idx = headers.index(col_name)
        reqs.append({"setDataValidation": {"range": {"sheetId": int(sheet_id), "startRowIndex": 0, "endRowIndex": 2, "startColumnIndex": col_idx, "endColumnIndex": col_idx + 1}}})
        reqs.append({
            "setDataValidation": {
                "range": {
                    "sheetId": int(sheet_id),
                    "startRowIndex": 2,
                    "endRowIndex": end_row,
                    "startColumnIndex": col_idx,
                    "endColumnIndex": col_idx + 1,
                },
                "rule": {
                    "condition": {"type": "ONE_OF_LIST", "values": values},
                    "strict": False,
                    "showCustomUi": True,
                },
            }
        })
    return reqs


def _col_letter(col_index_1based: int) -> str:
    n = max(1, int(col_index_1based))
    out: list[str] = []
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out.append(chr(ord("A") + rem))
    return "".join(reversed(out))

