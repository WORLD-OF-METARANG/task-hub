"""Recurrence detector, human follow-up ping analyzer & SLA classifier (GOV-RCA-12)."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from .signal_collector import is_bot_login

FOLLOWUP_PING_RE = re.compile(
    r"(?:لطفا|لطفاً|برطرف|پیگیری|رفع\s*نشده|هنوز|رسیدگی|"
    r"still\s+broken|please\s+fix|any\s+update|not\s+fixed|same\s+issue|\+1\b)",
    re.IGNORECASE,
)
INTERNAL_CHORE_TITLE_RE = re.compile(r"^\s*(?:fix|chore|ci|docs|refactor|test)\s*\([^)]*\)\s*:", re.IGNORECASE)
URL_HOST_PATH_RE = re.compile(r"https?://([a-z0-9.-]+)(/[^\s)\"'>]*)?", re.IGNORECASE)

SYMPTOM_CLUSTERS: dict[str, tuple[str, ...]] = {
    "auth_login_tunnel": (
        "لاگین", "ورود", "تونل زمان", "لودر", "ارجاع",
        "login", "oauth", "sso", "redirect", "auth", "session", "cookie", "token",
    ),
    "calendar_event_media": (
        "رویداد", "تقویم", "تصویر", "عکس", "آپدیت", "بروزرسانی",
        "calendar", "event", "image", "cache",
    ),
    "shop_3d_category": (
        "دسته بندی", "دسته‌بندی", "دسه بندی", "ایجاد", "تولید",
        "category", "categories", "shop", "3d",
    ),
}
SLA_HOURS = {"P0": 24, "P1": 72, "P2": 168}


def _parse_iso(ts: str) -> datetime | None:
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None
    except ValueError:
        return None


def normalize_persian_text(text: str) -> str:
    """Normalize Arabic/Persian character variants & ZWNJ for bilingual matching."""
    out = str(text or "").replace("\u200c", " ").replace("ي", "ی").replace("ك", "ک")
    return re.sub(r"\s+", " ", out).strip().lower()


def extract_symptom_signature(issue: dict[str, Any]) -> dict[str, Any]:
    """Extract normalized symptom clusters and URL endpoints from issue title/body."""
    raw = f"{issue.get('title', '')} {issue.get('body', '')}"
    combined = normalize_persian_text(raw)
    clusters = {
        name: [t for t in terms if normalize_persian_text(t) in combined]
        for name, terms in SYMPTOM_CLUSTERS.items()
    }
    clusters = {k: v for k, v in clusters.items() if v}
    urls = sorted({f"{m.group(1).lower()}{(m.group(2) or '').rstrip('/').lower()}" for m in URL_HOST_PATH_RE.finditer(raw)})
    return {"clusters": clusters, "urls": urls, "normalized_text": combined}


def detect_human_followup_pings(issue: dict[str, Any]) -> list[dict[str, Any]]:
    """Return human follow-up escalation comments matching Persian/English ping patterns."""
    pings: list[dict[str, Any]] = []
    for comment in issue.get("comments") or []:
        author, body = str(comment.get("author") or ""), str(comment.get("body") or "")
        if is_bot_login(author) or "METARANG-RCA-ID:" in body:
            continue
        if FOLLOWUP_PING_RE.search(normalize_persian_text(body)):
            pings.append({
                "author": author,
                "body": body.strip()[:240],
                "created_at": comment.get("created_at") or "",
                "url": comment.get("url") or "",
            })
    return pings


def find_cross_repo_recurrences(
    issue: dict[str, Any],
    historical_issues: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Detect cross-repo repeat symptoms spanning legacy:archived/closed and open issues."""
    sig = extract_symptom_signature(issue)
    if not sig["clusters"]:
        return []
    matches: list[dict[str, Any]] = []
    src_key = (issue.get("repo"), issue.get("number"))
    src_hosts = {u.split("/")[0] for u in sig["urls"] if u}

    for cand in historical_issues:
        if (cand.get("repo"), cand.get("number")) == src_key:
            continue
        cand_sig = extract_symptom_signature(cand)
        shared_clusters: list[str] = []
        shared_terms: list[str] = []
        for cname, hits in sig["clusters"].items():
            overlap = sorted(set(hits) & set(cand_sig["clusters"].get(cname) or []))
            if len(overlap) >= 2:
                shared_clusters.append(cname)
                shared_terms.extend(overlap)
        if not shared_clusters:
            continue
        cand_hosts = {u.split("/")[0] for u in cand_sig["urls"] if u}
        labels = [str(l).lower() for l in (cand.get("labels") or [])]
        is_archived = "legacy:archived" in labels or str(cand.get("state")).upper() == "CLOSED"
        same_author = str(cand.get("author") or "").lower() == str(issue.get("author") or "").lower()
        conf = 0.55 + (0.15 if (src_hosts & cand_hosts) else 0.0) + (0.15 if same_author else 0.0) + (0.1 if is_archived else 0.0)
        if conf >= 0.70:
            matches.append({
                "repo": cand["repo"],
                "number": int(cand["number"]),
                "ref": f"WORLD-OF-METARANG/{cand['repo']}#{cand['number']}",
                "url": cand.get("url") or f"https://github.com/WORLD-OF-METARANG/{cand['repo']}/issues/{cand['number']}",
                "state": cand.get("state", "CLOSED"),
                "is_legacy_archived": "legacy:archived" in labels,
                "shared_clusters": shared_clusters,
                "shared_terms": sorted(set(shared_terms)),
                "confidence": round(min(conf, 0.99), 2),
            })

    matches.sort(key=lambda m: (-m["confidence"], m["repo"], m["number"]))
    return matches[:5]


def hours_since_unacknowledged(issue: dict[str, Any], now_utc: datetime) -> float:
    """Return age in hours if the issue lacks any staff/RCA acknowledgement."""
    if issue.get("existing_rca_markers"):
        return 0.0
    author = str(issue.get("author") or "").lower()
    for c in issue.get("comments") or []:
        c_author = str(c.get("author") or "").lower()
        if c_author and c_author != author and not is_bot_login(c_author):
            return 0.0
    created = _parse_iso(str(issue.get("created_at") or ""))
    return max(0.0, (now_utc - created).total_seconds() / 3600.0) if created else 0.0


def evaluate_escalation_candidates(
    open_issues: list[dict[str, Any]],
    closed_issues: list[dict[str, Any]],
    *,
    now_utc: datetime | None = None,
    existing_ledger_ids: set[str] | None = None,
    max_escalations: int = 3,
) -> list[dict[str, Any]]:
    """Filter, score, and rank open issues requiring autonomous RCA milestone escalation."""
    now = now_utc or datetime.now(timezone.utc)
    ledger_ids = existing_ledger_ids or set()
    historical_pool = list(closed_issues) + list(open_issues)
    candidates: list[dict[str, Any]] = []

    for issue in open_issues:
        rca_id = str(issue.get("rca_id") or "")
        if rca_id in ledger_ids or rca_id in (issue.get("existing_rca_markers") or []):
            continue
        pings = detect_human_followup_pings(issue)
        if issue.get("bot_dispatched") and not pings:
            continue
        recurrences = find_cross_repo_recurrences(issue, historical_pool)
        unack_hours = hours_since_unacknowledged(issue, now)
        if INTERNAL_CHORE_TITLE_RE.search(str(issue.get("title") or "")) and not pings and not recurrences:
            continue

        triggers = [
            name for name, cond in (
                ("HUMAN_FOLLOWUP_PING", bool(pings)),
                ("CROSS_REPO_RECURRENCE", bool(recurrences)),
                ("UNACKNOWLEDGED_GT_48H", unack_hours >= 48.0),
            ) if cond
        ]
        if not triggers:
            continue

        profile = issue.get("reporter_profile") or {}
        sig = extract_symptom_signature(issue)
        is_auth = "auth_login_tunnel" in sig["clusters"]
        score = (
            int(profile.get("priority_weight") or 10)
            + (35 + min(len(pings) * 5, 15) if pings else 0)
            + (40 if recurrences else 0)
            + (20 if unack_hours >= 48.0 else 0)
            + (20 if is_auth else 0)
            + (25 if profile.get("is_verified_inspector") else 0)
        )
        if recurrences or (is_auth and (pings or profile.get("is_verified_inspector"))):
            severity = "P0"
        elif pings or profile.get("is_verified_inspector") or unack_hours >= 96.0:
            severity = "P1"
        else:
            severity = "P2"

        candidates.append({
            "issue": issue,
            "rca_id": rca_id,
            "triggers": triggers,
            "followup_pings": pings,
            "recurrences": recurrences,
            "supersedes": [r["ref"] for r in recurrences],
            "unacknowledged_hours": round(unack_hours, 1),
            "symptom_clusters": list(sig["clusters"].keys()),
            "symptom_urls": sig["urls"],
            "severity": severity,
            "sla_hours": SLA_HOURS[severity],
            "priority_score": score,
        })

    candidates.sort(key=lambda c: (-c["priority_score"], -c["unacknowledged_hours"], c["issue"]["repo"], c["issue"]["number"]))
    return candidates[: max(0, int(max_escalations))]
