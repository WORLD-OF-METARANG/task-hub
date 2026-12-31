"""Regression tests for INC-31..INC-51, Tab-16 truth hygiene, and workflow YAML block scalars."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SHEET_ERR_TOKENS = ("#REF!", "#NAME?", "#VALUE!", "#ERROR!", "#N/A", "#DIV/0!", "#NUM!")
VALID_STEP_KEYS = {
    "name", "id", "if", "uses", "run", "with", "env", "shell",
    "working-directory", "continue-on-error", "timeout-minutes",
}


def _check_run_block_scalars(yml_text: str) -> list[str]:
    lines, errors, i = yml_text.splitlines(), [], 0
    while i < len(lines):
        ln = lines[i]
        if re.match(r"^(\s*)(?:-\s+)?run:\s*\|\s*$", ln):
            stripped = ln.lstrip(" ")
            base = len(ln) - len(stripped) + (2 if stripped.startswith("- ") else 0)
            i, heredoc = i + 1, None
            while i < len(lines):
                cur = lines[i]
                if not cur.strip():
                    i += 1
                    continue
                ind, s_cur = len(cur) - len(cur.lstrip(" ")), cur.strip()
                if heredoc:
                    if s_cur == heredoc:
                        heredoc = None
                    i += 1
                    continue
                if hd := re.search(r"<<-?\s*[\x27\x22]?([A-Za-z0-9_]+)[\x27\x22]?", s_cur):
                    heredoc = hd.group(1)
                if ind > base:
                    i += 1
                    continue
                if ind == base:
                    km = re.match(r"^([A-Za-z0-9_-]+)\s*:", s_cur)
                    if km and km.group(1) in VALID_STEP_KEYS:
                        break
                    errors.append(f"L{i+1}: {s_cur}")
                    break
                if s_cur.startswith(("- ", "#")) or re.match(r"^[A-Za-z0-9_-]+\s*:", s_cur):
                    break
                errors.append(f"L{i+1}: {s_cur}")
                break
            continue
        i += 1
    return errors


def test_task_hub_workflows_have_valid_run_block_scalars_and_no_backfill_mask() -> None:
    wf_dir = ROOT / ".github" / "workflows"
    for wf in sorted(wf_dir.glob("*.yml")):
        txt = wf.read_text(encoding="utf-8")
        assert _check_run_block_scalars(txt) == [], f"Broken YAML block scalar in {wf.name}"
    bsr = (wf_dir / "build-science-resume.yml").read_text(encoding="utf-8")
    assert "github_parity_backfill.py ||" not in bsr


def test_forensic_incident_lessons_contains_51_guardrails_and_zero_sheet_err_tokens() -> None:
    raw = (ROOT / "ledger" / "forensic-incident-lessons.json").read_text(encoding="utf-8")
    for tok in SHEET_ERR_TOKENS:
        assert tok not in raw, f"Literal sheet error token {tok} forbidden in prose ledger"
    doc = json.loads(raw)
    incs = doc.get("incidents") or []
    ids = {str(x.get("incident_id")) for x in incs}
    assert len(incs) == 51 and doc.get("total_incidents") == 51
    for n in range(1, 52):
        assert f"INC-{n:02d}" in ids


def test_automations_registry_clean_paths_and_honest_health() -> None:
    doc = json.loads((ROOT / "ledger" / "automations-registry.json").read_text(encoding="utf-8"))
    items = doc.get("items") or []
    exp_sha = hashlib.sha256(
        json.dumps({"headers": doc.get("headers"), "items": items}, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    assert doc.get("content_sha256") == exp_sha and doc.get("row_count") == 90
    healthy = 0
    for it in items:
        aid, art, h = str(it.get("auto_id")), str(it.get("artifact_path")), str(it.get("live_health_status")).upper()
        if "TO_BUILD" not in h and "QUEUED" not in h:
            assert "(metarang-" not in art and "(world-of-metarang" not in art and "(v1.4.0)" not in art
        if aid == "AUTO-078":
            assert "scripts/sheets-modules/07_WaveMergeDispatcher.gs" in art
        if aid == "AUTO-084":
            assert str(it.get("cron_schedule_utc")) == "NONE" and "FAIL" in h
        if "TO_BUILD" not in h and "QUEUED" not in h and not any(k in h for k in ("DRIFT", "FAIL", "ERROR", "NEEDS_FIX", "NEEDS_", "STALE", "DEGRADED")):
            healthy += 1
    assert healthy >= 60
