"""Tab 4 Builder — DAO_Prompt_Votes 13-Col Multi-Wave Had-e-Tasar Vote Ledger & Live Col L Formula (<= 90 LOC)."""
from __future__ import annotations

import re
from typing import Any

from sheets_compiler.workbook_tab_formulas import dao_vote_formula

DAO_VOTES_HEADERS = [
    "VOTE_ID", "PROMPT_ID", "WAVE_ID", "DISCUSSION_URL", "GITHUB_VOTER", "CITIZEN_ID", "API_VERIFY_STATUS",
    "CRAWLED_CITIZEN_SCORE", "CITIZEN_LEVEL_ROLE", "HAD_E_TASAR_CAPACITY", "VOTE_DIRECTION", "EFFECTIVE_VOTE_UNITS", "VOTED_AT_UTC",
]
_SAFE_URL_PREFIX = "https://github.com/WORLD-OF-METARANG/"
_SAFE_LOGIN_RE = re.compile(r"^[A-Za-z0-9_.\[\]-]{1,60}$")


def _safe_text(val: Any, fallback: str = "") -> str:
    txt = str(val if val is not None else fallback).replace("\r", " ").replace("\n", " ").strip()[:160]
    return ("'" + txt) if txt.startswith(("=", "+", "-", "@", "\t")) else (txt or fallback)


def _safe_disc_url(raw_url: Any) -> str:
    u = str(raw_url or "").strip()
    return u if u.startswith(_SAFE_URL_PREFIX) else "https://github.com/WORLD-OF-METARANG/dao-governance/discussions"


def _genesis_row(wid: str, p: dict[str, Any], now_iso: str) -> list[Any]:
    return [f"GENESIS-{wid}", _safe_text(p.get("prompt_id") or f"PROMPT-{wid}"), wid, _safe_disc_url(p.get("discussion_url")), "world-of-metarang-governance-app[bot]", "SYSTEM-DAO", "GENESIS_READY", 0, "L13 (LegislatorTarget)", 16369, "AWAITING_VOTES", 0, _safe_text(p.get("published_at_utc") or now_iso)]


def build_dao_prompt_votes_rows(dao_votes_doc: dict[str, Any], reconciled: dict[str, Any], now_iso: str, include_all_waves: bool = True) -> list[list[Any]]:
    prompts_raw = (dao_votes_doc or {}).get("prompts") or {}
    prompts_map = prompts_raw if isinstance(prompts_raw, dict) else {}
    waves = (reconciled or {}).get("waves") or []
    top_wid = _safe_text((waves[0] if waves else {}).get("wave_id") or "GOV-WAVE-01", "GOV-WAVE-01")
    all_wids = list(dict.fromkeys([w for w in [top_wid, *sorted(prompts_map.keys())] if w in prompts_map]))
    wids = all_wids if include_all_waves else ([top_wid] if (top_wid in prompts_map and (prompts_map.get(top_wid) or {}).get("votes")) else all_wids)
    rows: list[list[Any]] = []
    for wid in wids:
        p = prompts_map.get(wid) or {}
        w_votes = [x for x in (p.get("votes") or []) if isinstance(x, dict)]
        if not w_votes and (wid == top_wid or p.get("discussion_url")):
            rows.append(_genesis_row(wid, p, now_iso))
            continue
        for v in w_votes:
            voter = str(v.get("github_voter") or "").strip()
            safe_voter = voter if _SAFE_LOGIN_RE.fullmatch(voter) else _safe_text(voter, "INVALID_LOGIN")
            direction = str(v.get("vote_direction") or "APPROVE").upper()
            if direction not in ("APPROVE", "VETO", "AWAITING_VOTES"):
                direction = "VETO"
            r1 = len(rows) + 2
            rows.append([
                _safe_text(v.get("vote_id") or f"VOTE-{wid}-ANON"), _safe_text(v.get("prompt_id") or f"PROMPT-{wid}"),
                _safe_text(v.get("wave_id") or wid), _safe_disc_url(v.get("discussion_url") or p.get("discussion_url")),
                safe_voter, _safe_text(v.get("citizen_id") or "GUEST", "GUEST"), _safe_text(v.get("api_verify_status") or "GUEST_1_UNIT"),
                max(0, int(v.get("crawled_citizen_score") or 0)), _safe_text(v.get("citizen_level_role") or "L0 (Guest)"),
                max(0, int(v.get("had_e_tasar_capacity") or 1)), direction, dao_vote_formula(r1),
                _safe_text(v.get("voted_at_utc") or p.get("published_at_utc") or now_iso),
            ])
    if not rows:
        rows.append(_genesis_row(top_wid, prompts_map.get(top_wid) or {}, now_iso))
    return rows
