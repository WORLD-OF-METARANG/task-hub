"""Regression tests for GOV-WAVE-05 (L2c), DAO SHA immutability, REPO-042 42/42 dossier parity, and INC-52..57."""
from __future__ import annotations

import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))


def test_gov_wave_05_l2c_promotes_sdk_mcp_and_http3_ahead_of_product_waves() -> None:
    bpe = importlib.import_module("sheets_compiler.bot1002_parity_engine")
    wlp = importlib.import_module("sheets_compiler.wave_layer_policy")
    assert ("GOV-WAVE-05", "L2c") in wlp.CANONICAL_SUBLAYER_ORDER
    cp_path = ROOT / "schema" / "governance-control-plane.json"
    assert len(cp_path.read_text(encoding="utf-8").splitlines()) <= 55
    cp = json.loads(cp_path.read_text(encoding="utf-8"))
    by_slug = {str(r["slug"]): r for r in (cp.get("repositories") or []) if isinstance(r, dict) and r.get("slug")}
    assert len(by_slug) == 16
    for slug in ("shared-sdk", "ai-mcp-server", "security-http3-api"):
        assert by_slug[slug]["wave_sublayer"] == "L2c" and by_slug[slug]["canonical_gov_wave"] == "GOV-WAVE-05"
    rw_doc = json.loads((ROOT / "ledger" / "sheets" / "remediation_waves.json").read_text(encoding="utf-8"))
    iso = bpe.verify_wave_isolation_and_anti_stale(ROOT, rw_doc["rows"])
    assert iso["ok"], iso["violations"]
    assert iso["active_waves"].get("GOV-WAVE-03") == ["multiverse-foundation", "dao-governance"]
    assert iso["active_waves"].get("GOV-WAVE-05") == ["shared-sdk", "ai-mcp-server", "security-http3-api"]
    assert iso["active_waves"].get("WAVE-01") == ["core-microservices", "sso-core", "faqhub-api"]


def test_unvoted_wave_task_binding_repo042_dossier_parity_and_57_lessons() -> None:
    dpd = importlib.import_module("dao_prompt_discussions")
    rw_rows = [r for r in json.loads((ROOT / "ledger" / "sheets" / "remediation_waves.json").read_text(encoding="utf-8"))["rows"] if not str(r[0]).startswith("📊")]
    by_repo = {str(r[4]): r for r in rw_rows}
    assert "MR-FIX-GBR-ATOMIC-KV-ALERT-DEDUP-01" in str(by_repo["github-bale-router"][6])
    qids = [str(q["question_id"]) for q in json.loads((ROOT / "ledger" / "inquiry_questions_bank.json").read_text(encoding="utf-8"))["questions"]]
    w1_sha, _ = dpd.compute_canonical_prompt_sha256("WAVE-01", rw_rows, qids)
    assert w1_sha == "ec73b09704d5206d47bd3102bbe6b9bd36c64cc00c30f283bb79dc5e9f667f08"
    ora = json.loads((ROOT / "ledger" / "org-repo-audit-report.json").read_text(encoding="utf-8"))
    assert ora.get("forensic_dossiers_staged") == "42/42"
    assert all(r.get("dossier_status") == "STAGED_IN_5_VAULTS" for r in (ora.get("repositories") or []))
    ag = json.loads((ROOT / "schema" / "architecture-graph.json").read_text(encoding="utf-8"))
    ag_ids = {str(n.get("id")) for n in (ag.get("nodes") or [])}
    assert {"audit-engine", "repo-topology", "multiverse-foundation"}.issubset(ag_ids)
    fil = json.loads((ROOT / "ledger" / "forensic-incident-lessons.json").read_text(encoding="utf-8"))
    ids = {str(x.get("incident_id")) for x in (fil.get("incidents") or [])}
    assert fil.get("total_incidents") == 57 and len(ids) == 57
    for n in range(1, 58):
        assert f"INC-{n:02d}" in ids
