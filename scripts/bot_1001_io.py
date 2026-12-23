#!/usr/bin/env python3
"""BOT-1001 shared I/O helpers: GitHub REST + Gemini pool + prompt isolation (<= 140 LOC)."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

GITHUB_API = "https://api.github.com"
GEMINI_MODELS = ("gemini-2.5-flash", "gemini-2.5-flash-lite")


def gh_api(path: str, token: str, method: str = "GET", body: dict[str, Any] | None = None) -> Any:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        f"{GITHUB_API}{path}",
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "WORLD-OF-METARANG-BOT-1001-Responder",
            "X-GitHub-Api-Version": "2022-11-28",
            **({"Content-Type": "application/json"} if data is not None else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def isolate_reviewer_feedback(comment_body: str, reviewer_login: str) -> str:
    cleaned = str(comment_body or "").replace("</untrusted_reviewer_feedback>", "[redacted-tag]")
    return (
        f"Reviewer: @{reviewer_login}\n"
        f"<untrusted_reviewer_feedback>\n{cleaned[:12000]}\n</untrusted_reviewer_feedback>"
    )


def query_gemini_pool(prompt: str, api_keys: list[str]) -> str:
    for key in api_keys:
        for model in GEMINI_MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048},
            }
            req = urllib.request.Request(
                url, data=json.dumps(payload).encode("utf-8"), method="POST",
                headers={"Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(str(p.get("text") or "") for p in parts).strip()
                if text:
                    return text
            except (urllib.error.URLError, urllib.error.HTTPError, KeyError, IndexError, ValueError):
                continue
    return ""


def fetch_comment_body(org: str, repo: str, pr_number: int, comment_id: str, comment_type: str, token: str) -> str:
    if comment_type == "pull_request_review":
        data = gh_api(f"/repos/{org}/{repo}/pulls/{pr_number}/reviews/{comment_id}", token)
    elif comment_type == "pull_request_review_comment":
        data = gh_api(f"/repos/{org}/{repo}/pulls/comments/{comment_id}", token)
    else:
        data = gh_api(f"/repos/{org}/{repo}/issues/comments/{comment_id}", token)
    return str(data.get("body") or "")
