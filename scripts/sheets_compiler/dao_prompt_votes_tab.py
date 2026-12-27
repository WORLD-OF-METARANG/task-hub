"""Tab 4 Builder — DAO_Prompt_Votes 13-Col Had-e-Tasar Vote Ledger & Formula-Injection Guard (<= 90 LOC)."""
from __future__ import annotations

import re
from typing import Any

DAO_VOTES_HEADERS = [
    "VOTE_ID", "PROMPT_ID", "WAVE_ID", "DISCUSSION_URL",
    "GITHUB_VOTER", "CITIZEN_ID", "API_VERIFY_STATUS",
    "CRAWLED_CITIZEN_SCORE", "CITIZEN_LEVEL_ROLE", "HAD_E_TASAR_CAPACITY",
    "VOTE_DIRECTION", "EFFECTIVE_VOTE_UNITS", "VOTED_AT_UTC",
]
_SAFE_URL_PREFIX = "https://github.com/WORLD-OF-METARANG/"
_SAFE_LOGIN_RE = re.compile(r"^[A-Za-z0-9_.\[\]-]{1,60}$")


def _safe_text(val: Any, fallback: str = "") -> str:
    txt = str(val if val is not None else fallback).replace("\r", " ").replace("\n", " ").strip()[:160]
    if txt.startswith(("=", "+", "-", "@", "\t")):
        return "'" + txt
    return txt or fallback


def _safe_disc_url(raw_url: Any) -> str:
    u = str(raw_url or "").strip()
    return u if u.startswith(_SAFE_URL_PREFIX) else "https://github.com/WORLD-OF-METARANG/dao-governance/discussions"


def build_dao_prompt_votes_rows(
    dao_votes_doc: dict[str, Any],
    reconciled: dict[str, Any],
    now_iso: str,
) -> list[list[Any]]:
    prompts_raw = (dao_votes_doc or {}).get("prompts") or {}
    prompts_map = prompts_raw if isinstance(prompts_raw, dict) else {}
    waves = (reconciled or {}).get("waves") or []
    top_wid = _safe_text((waves[0] if waves else {}).get("wave_id") or "WAVE-01", "WAVE-01")
    rows: list[list[Any]] = []
    for wid in sorted(prompts_map.keys()):
        p = prompts_map.get(wid) or {}
        for v in (p.get("votes") or []):
            if not isinstance(v, dict):
                continue
            voter = str(v.get("github_voter") or "").strip()
            safe_voter = voter if _SAFE_LOGIN_RE.fullmatch(voter) else _safe_text(voter, "INVALID_LOGIN")
            direction = str(v.get("vote_direction") or "APPROVE").upper()
            if direction not in ("APPROVE", "VETO", "AWAITING_VOTES"):
                direction = "VETO"
            rows.append([
                _safe_text(v.get("vote_id") or f"VOTE-{wid}-ANON"),
                _safe_text(v.get("prompt_id") or f"PROMPT-{wid}"),
                _safe_text(v.get("wave_id") or wid),
                _safe_disc_url(v.get("discussion_url") or p.get("discussion_url")),
                safe_voter,
                _safe_text(v.get("citizen_id") or "GUEST", "GUEST"),
                _safe_text(v.get("api_verify_status") or "GUEST_1_UNIT"),
                max(0, int(v.get("crawled_citizen_score") or 0)),
                _safe_text(v.get("citizen_level_role") or "L0 (Guest)"),
                max(0, int(v.get("had_e_tasar_capacity") or 1)),
                direction,
                float(v.get("effective_vote_units") or 0) if isinstance(v.get("effective_vote_units"), float) else int(v.get("effective_vote_units") or 0),
                _safe_text(v.get("voted_at_utc") or p.get("published_at_utc") or now_iso),
            ])
    if not rows:
        top_p = prompts_map.get(top_wid) or {}
        rows.append([
            f"GENESIS-{top_wid}",
            f"PROMPT-{top_wid}",
            top_wid,
            _safe_disc_url(top_p.get("discussion_url")),
            "world-of-metarang-governance-app[bot]",
            "SYSTEM-DAO",
            "GENESIS_READY",
            0,
            "L13 (LegislatorTarget)",
            16369,
            "AWAITING_VOTES",
            0,
            _safe_text(top_p.get("published_at_utc") or now_iso),
        ])
    return rows
