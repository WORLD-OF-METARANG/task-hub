"""Companion module slice_01 for sync_master_sheets_ledgers.py."""
from __future__ import annotations

from typing import Any
from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[2]

ORG_BASE = ROOT.parent

ORG = "WORLD-OF-METARANG"

MIN_PROSE_WORDS = 351

BOILERPLATE_MARKERS = (
    "Within the forty-repository WORLD-OF-METARANG international open-source metaverse ecosystem,",
    "در معماری یکپارچه چهل مخزنی سازمان بین‌المللی WORLD-OF-METARANG (متاورس رنگ)، مخزن",
    "Architecture, Implementation & CI Gate Verification in ",
)

def _load_sheets_domain_meta() -> dict[str, Any]:
    fp = ROOT / "schema" / "repo-domain-metadata.json"
    return json.loads(fp.read_text(encoding="utf-8")) if fp.is_file() else {}

_SHEETS_META = _load_sheets_domain_meta()

CONTROL_PLANE_WEIGHTS: dict[str, float] = {
    str(k): float(v) for k, v in (_SHEETS_META.get("control_plane_weights") or {}).items()
}

STACK_TTFG_MINUTES: dict[str, float] = {
    "declarative-schema-or-ci": 1.6,
    "cloudflare-workers": 2.4,
    "node": 4.2,
    "python": 3.1,
    "go": 4.8,
    "php-laravel": 5.4,
    "solidity-foundry": 4.5,
    "unity-3d": 6.2,
    "multi-stack": 3.5,
}

DEVICE_TIER_MAP: dict[str, dict[str, Any]] = {
    k: {
        "label": str(v.get("label", k)),
        "enabling_repos": set(v.get("enabling_repos") or []),
        "weight": float(v.get("weight", 0.0)),
    }
    for k, v in (_SHEETS_META.get("device_tier_map") or {}).items()
}

OPEN_WAVE_PR_OVERLAY: dict[str, tuple[str, str]] = {
    str(k): (str(v[0]), str(v[1]))
    for k, v in (_SHEETS_META.get("open_wave_pr_overlay") or {}).items()
    if isinstance(v, list) and len(v) >= 2
}
