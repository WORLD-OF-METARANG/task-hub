"""Regression tests for REPO-041 registration, 41/41 7-lang README counter, and MFL Quadratic Cascade Slicer."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import mfl_bottleneck_slicer  # noqa: E402
import sync_master_sheets_ledgers  # noqa: E402


class TestMflCascadeAndRepo041(unittest.TestCase):
    def test_repo041_registered_and_41_of_41_readmes_synced(self) -> None:
        reg = json.loads((ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
        self.assertEqual(reg["total_repositories"], 41)
        r41 = next((r for r in reg["repositories"] if r.get("name") == "multiverse-foundation"), None)
        self.assertIsNotNone(r41)
        self.assertEqual(r41["repo_id"], "REPO-041")
        self.assertEqual(r41["target_license"], "AGPL-3.0")

        summary = json.loads((ROOT / "ledger" / "audit-summary-latest.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["total_repositories"], 41)
        self.assertEqual(summary["readme_7lang_merged_count"], 41)
        self.assertEqual(summary["readme_7lang_synced_repos"], "41/41")
        self.assertEqual(summary["forensic_dossiers_staged"], "41/41")

    def test_standalone_ci_fallback_preserves_41_of_41_status(self) -> None:
        prior = {
            "nonexistent-ci-sibling": {
                "readme_pr_status": "MERGED",
                "locales_synced": "7/7 SYNCED",
                "dossier_status": "STAGED_IN_5_VAULTS",
                "forensic_stage": "stage1-core",
                "stability_score_pct": 94,
            }
        }
        stage, pr_st, loc_st, micro, dossier_st, stab = sync_master_sheets_ledgers.resolve_dynamic_repo_forensic_status(
            "nonexistent-ci-sibling",
            {"layer": "core"},
            set(),
            {},
            prior,
        )
        self.assertEqual(pr_st, "MERGED")
        self.assertEqual(loc_st, "7/7 SYNCED")
        self.assertEqual(dossier_st, "STAGED_IN_5_VAULTS")
        self.assertTrue(micro)
        self.assertEqual(stab, 94)

    def test_quadratic_cascade_slicer_2_4_16_convergence_and_safety_toggle(self) -> None:
        self.assertFalse(mfl_bottleneck_slicer.MFL_CASCADE_AUTO_SPAWN_ENABLED)
        self.assertEqual(mfl_bottleneck_slicer.MAX_WAVE_FANOUT, 16)
        sample_report = {
            "repo_slug": "ai-npc-engine",
            "bottleneck_score": 100.0,
            "audit_readiness_pct": 77.0,
            "findings": [
                {"id": "SEC-NPC-01", "severity": "CRITICAL", "location": "src/auth.py", "summary": "Auth hardening"},
                {"id": "SEC-NPC-02", "severity": "HIGH", "location": ".github/workflows/metarang-core.yml", "summary": "CI pin"},
            ],
        }
        tree = mfl_bottleneck_slicer.build_quadratic_cascade_tree(sample_report, auto_spawn_enabled=False)
        self.assertFalse(tree["auto_spawn_enabled"])
        self.assertEqual(tree["convergence"]["wave_counts"], [2, 4, 16])
        self.assertTrue(tree["convergence"]["converged_to_atomic_leaves"])
        self.assertTrue(tree["convergence"]["wave_4_spawn_suppressed"])
        self.assertEqual(tree["idempotency_keys"]["wave_3"], "mfl_wave_spawned:ai-npc-engine:EP-MFL-CORE-00:3")


if __name__ == "__main__":
    unittest.main()
