"""Shared GitHub REST & GraphQL HTTP transport helpers for rca_engine (stdlib-only)."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

USER_AGENT = "WORLD-OF-METARANG-RCA-Engine/1.0"
RETRYABLE_HTTP_CODES = frozenset({429, 500, 502, 503, 504})


def gh_request(
    method: str,
    endpoint: str,
    token: str | None = None,
    payload: dict[str, Any] | None = None,
    *,
    timeout: int = 20,
    max_attempts: int = 3,
) -> tuple[int, Any]:
    """Send an authenticated GitHub REST API request and return (http_status, parsed_json)."""
    url = endpoint if endpoint.startswith("https://") else f"https://api.github.com/{endpoint.lstrip('/')}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
    for attempt in range(1, max(1, max_attempts) + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            try:
                parsed = json.loads(body) if body else {"error": str(exc)}
            except json.JSONDecodeError:
                parsed = {"error": body or str(exc)}
            if exc.code in RETRYABLE_HTTP_CODES and attempt < max_attempts:
                ra = (exc.headers.get("Retry-After") if exc.headers else None) or ""
                time.sleep(min(int(ra), 10) if ra.isdigit() else min(2 ** (attempt - 1), 4))
                continue
            return exc.code, parsed
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
            if attempt < max_attempts and not isinstance(exc, json.JSONDecodeError):
                time.sleep(min(2 ** (attempt - 1), 4))
                continue
            return 0, {"error": str(exc)}
    return 0, {"error": "Exhausted retry budget"}


def graphql_request(query: str, token: str, *, timeout: int = 25) -> dict[str, Any]:
    """Execute a GitHub GraphQL query and return its `data` dict."""
    status, payload = gh_request(
        "POST",
        "https://api.github.com/graphql",
        token=token,
        payload={"query": query},
        timeout=timeout,
    )
    if status != 200 or not isinstance(payload, dict):
        raise RuntimeError(f"GraphQL HTTP {status}: {str(payload)[:240]}")
    if payload.get("errors") and not payload.get("data"):
        raise RuntimeError(f"GraphQL error: {payload['errors'][:2]}")
    return payload.get("data") or {}
