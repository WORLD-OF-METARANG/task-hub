"""13-Tier Had-e-Tasar Citizen Crawler, Anti-Spoof Verifier & Progressive Burn Engine (<= 118 LOC)."""
from __future__ import annotations

import hashlib
import http.client
import json
from pathlib import Path
import re
from typing import Any
import urllib.parse

ALLOWED_CITIZEN_HOSTS = ("api.metarang.com", "api.rgb.irpsc.com")
CITIZEN_CODE_RE = re.compile(r"\b([A-Za-z]{2}-\d{5,10})\b")
GOVERNANCE_TIERS: dict[int, tuple[str, int, int]] = {
    0: ("Guest", 0, 1), 1: ("Citizen", 10, 1), 2: ("Reporter", 1000, 3), 3: ("Contributor", 3000, 8),
    4: ("Developer", 8000, 18), 5: ("Inspector", 18000, 36), 6: ("Merchant", 36000, 76), 7: ("Advocate", 76000, 166),
    8: ("City Council", 166000, 366), 9: ("Mayor", 366000, 796), 10: ("Governor", 796000, 1696),
    11: ("Commissioner", 1696000, 3696), 12: ("Arbitrator", 3696000, 7896), 13: ("Legislator", 7896000, 16369),
}
ROLE_SLUG_TO_LEVEL: dict[str, int] = {
    "citizen": 1, "شهروند": 1, "reporter": 2, "خبرنگار": 2, "contributor": 3, "مشارکت‌کننده": 3, "مشارکت کننده": 3,
    "developer": 4, "توسعه‌دهنده": 4, "توسعه دهنده": 4, "inspector": 5, "بازرس": 5, "merchant": 6, "تاجر": 6,
    "advocate": 7, "دادخواه": 7, "city council": 8, "city-council": 8, "city_council": 8, "شورای شهر": 8,
    "mayor": 9, "شهردار": 9, "governor": 10, "فرماندار": 10, "commissioner": 11, "کارگزار": 11,
    "arbitrator": 12, "داور": 12, "legislator": 13, "دادگذار": 13,
}
TIER_PREFIX_MAP = {"L7": 13, "L6": 12, "L5": 10, "L4": 8, "L3": 6, "L2": 5, "L1": 4}


def tier_slug_to_level(tier_slug: str) -> int:
    return TIER_PREFIX_MAP.get(str(tier_slug or "").strip().upper().split("_", 1)[0], 1)

def compute_progressive_vote_impact(raw_amount: float, voter_level: int, target_level: int = 13) -> dict[str, float]:
    raw = float(raw_amount)
    if voter_level <= target_level:
        return {"effective_vote": round(raw, 4), "burned_amount": 0.0}
    delta_l = voter_level - target_level
    burn_ratio = 1.0 - (0.85 ** delta_l)
    burned = raw * burn_ratio
    eff = (raw - burned) / (2 ** (delta_l // 2))
    return {"effective_vote": round(eff, 4), "burned_amount": round(burned, 4)}

def _https_get_citizen(host: str, path: str, timeout: int = 6) -> tuple[int, dict[str, Any]]:
    if host not in ALLOWED_CITIZEN_HOSTS:
        raise ValueError("Disallowed citizen API host")
    try:
        conn = http.client.HTTPSConnection(host, timeout=timeout)
        conn.request("GET", path, headers={"Accept": "application/json", "User-Agent": "MetaRang-DAO-Governance/2.9"})
        resp = conn.getresponse(); raw = resp.read().decode("utf-8", errors="replace"); st = int(resp.status); conn.close()
        doc = json.loads(raw) if raw.strip() else {}
        return st, (doc if isinstance(doc, dict) else {})
    except (OSError, ValueError):
        return 503, {}

def parse_citizen_api_payload(payload: dict[str, Any]) -> dict[str, Any]:
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    try: score = max(0, int(float(data.get("score") or 0)))
    except (TypeError, ValueError): score = 0
    score_tier = max((lv for lv in range(1, 14) if score >= GOVERNANCE_TIERS[lv][1]), default=1)
    cur, cur_tier = data.get("current_level"), 0
    if isinstance(cur, dict):
        cur_tier = max((ROLE_SLUG_TO_LEVEL.get(str(cur.get(k) or "").strip().lower(), 0) for k in ("slug", "name", "title")), default=0)
        for nk in ("level", "id"):
            if cur_tier == 0 and str(cur.get(nk) or "").isdigit() and 1 <= int(cur[nk]) <= 13: cur_tier = int(cur[nk])
    elif isinstance(cur, (int, str)):
        s = str(cur).strip().lower(); cur_tier = ROLE_SLUG_TO_LEVEL.get(s, int(s) if s.isdigit() and 1 <= int(s) <= 13 else 0)
    ach = data.get("achieved_levels")
    ach_tier = min(13, max(1, len(ach))) if isinstance(ach, list) and len(ach) > 0 else 0
    level = min(13, max(1, max(score_tier, cur_tier, ach_tier)))
    role, _, cap = GOVERNANCE_TIERS[level]
    return {"score": score, "score_tier": score_tier, "level": level, "role": role, "had_e_tasar_capacity": cap, "developer_plus": level >= 4}


def load_contributor_bindings(hub_root: Path, contributors_doc: dict[str, Any] | None = None) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    p = hub_root / "ledger/contributors-xp.json"
    doc = contributors_doc if contributors_doc is not None else (json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {})
    l2c, c2l, c2s = {}, {}, {}
    for rec in (doc.get("contributors") or []):
        if isinstance(rec, dict) and not rec.get("is_unclaimed"):
            lg, cid = str(rec.get("github_login") or "").strip().lower(), str(rec.get("citizen_id") or "").strip().upper()
            if lg and cid and CITIZEN_CODE_RE.fullmatch(cid): l2c[lg], c2l[cid], c2s[cid] = cid, lg, str(rec.get("tier_slug") or "")
    return l2c, c2l, c2s

def _persist_citizen_cache(cache_path: Path, entry: dict[str, Any]) -> None:
    prev = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.is_file() else {}
    citizens = {**(prev.get("citizens") or {}), str(entry["citizen_id"]).upper(): entry}
    digest = hashlib.sha256(json.dumps(citizens, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    if prev.get("content_sha256") != digest:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps({"schema_version": "1.0.0", "content_sha256": digest, "citizens": dict(sorted(citizens.items()))}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

def crawl_citizen_profile(citizen_code: str, hub_root: Path, fallback_tier_slug: str = "", allow_network: bool = True, persist_cache: bool = True, http_get_fn=None) -> dict[str, Any]:
    norm_cid, cache_path, getter = str(citizen_code or "").strip().upper(), hub_root / "ledger/citizen_impact_cache.json", (http_get_fn or _https_get_citizen)
    if allow_network and CITIZEN_CODE_RE.fullmatch(norm_cid):
        for host in ALLOWED_CITIZEN_HOSTS:
            st, doc = getter(host, f"/api/citizen/{urllib.parse.quote(norm_cid.lower())}")
            data = doc.get("data") if isinstance(doc, dict) else None
            if st == 200 and ((isinstance(data, dict) and data) or "score" in doc or "current_level" in doc):
                entry = {"citizen_id": norm_cid, "status": f"LIVE_VERIFIED:{host}", **parse_citizen_api_payload(doc)}
                if persist_cache: _persist_citizen_cache(cache_path, entry)
                return entry
    cached = ((json.loads(cache_path.read_text(encoding="utf-8")).get("citizens") or {}) if cache_path.is_file() else {}).get(norm_cid)
    if isinstance(cached, dict) and str(cached.get("status") or "").startswith("LIVE_VERIFIED") and http_get_fn is None:
        return {**cached, "status": "CACHED_LIVE_VERIFIED"}
    lv = tier_slug_to_level(fallback_tier_slug); role, floor_score, cap = GOVERNANCE_TIERS[lv]
    entry = {"citizen_id": norm_cid, "status": "FALLBACK_LEDGER_TIER", "score": floor_score, "score_tier": lv, "level": lv, "role": role, "had_e_tasar_capacity": cap, "developer_plus": lv >= 4}
    if persist_cache and norm_cid: _persist_citizen_cache(cache_path, entry)
    return entry

def resolve_voter_impact(github_login: str, claimed_citizen_id: str = "", hub_root: Path | None = None, target_level: int = 13, spent_budget: float = 0.0, allow_network: bool = True, persist_cache: bool = True, contributors_doc: dict[str, Any] | None = None, http_get_fn=None) -> dict[str, Any]:
    root, lg, claimed = (hub_root or Path(__file__).resolve().parents[2]), str(github_login or "").strip().lower(), str(claimed_citizen_id or "").strip().upper()
    l2c, c2l, c2s = load_contributor_bindings(root, contributors_doc); bound = l2c.get(lg, "")
    if claimed and ((c2l.get(claimed, "") and c2l[claimed] != lg) or (bound and bound.upper() != claimed.upper())):
        return {"status": "SPOOF_REJECTED", "citizen_id": claimed, "score": 0, "level": 0, "role": "SpoofRejected", "had_e_tasar_capacity": 0, "available_capacity": 0, "effective_units": 0, "burned_units": 0.0, "developer_plus": False}
    if not bound:
        av = max(0, int(1 - max(0.0, float(spent_budget))))
        return {"status": "GUEST_1_UNIT", "citizen_id": "GUEST", "score": 0, "level": 0, "role": "Guest", "had_e_tasar_capacity": 1, "available_capacity": av, "effective_units": av, "burned_units": 0.0, "developer_plus": False}
    prof = crawl_citizen_profile(bound, root, fallback_tier_slug=c2s.get(bound, ""), allow_network=allow_network, persist_cache=persist_cache, http_get_fn=http_get_fn)
    avail = max(0.0, float(prof["had_e_tasar_capacity"]) - max(0.0, float(spent_budget)))
    prog = compute_progressive_vote_impact(avail, int(prof["level"]), target_level=target_level)
    return {**prof, "available_capacity": avail, "effective_units": int(round(prog["effective_vote"])) if int(prof["level"]) <= target_level else prog["effective_vote"], "burned_units": prog["burned_amount"]}
