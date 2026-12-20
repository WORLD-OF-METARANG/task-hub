"""Unit tests for MFL blame calibration (PRE_MIGRATION_BASELINE & Rule 5 single-wave non-escalation)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mfl_parallel_engine as mfl


def test_pre_migration_bulk_import_detection():
    for subj in (
        "Initial release",
        "Initial Commit",
        "Initial commit from Create Next App",
        "Migrated from laravel/livewire to laravel-api/nextjs-frontend",
        "Extract unchanged SSO frontend into independent Next.js repository",
        "Set up a fresh Laravel app",
        "Add files via upload (#10)",
        "HadETasarEngine  files via upload (#13)",
        "Add New Files Grpc",
        "Base Build",
        "add files",
        "Update and rename PSD.sol.txt to PSD.sol",
    ):
        assert mfl.is_pre_migration_or_bulk_import_commit(subj) is True, f"Expected PRE_MIGRATION_BASELINE for: {subj}"

    for subj in (
        "feat(auth): add OAuth2 PKCE verification (#42)",
        "fix(api): prevent SQL injection in query builder (#88)",
        "refactor: modernize national map frontend (#7)",
    ):
        assert mfl.is_pre_migration_or_bulk_import_commit(subj) is False, f"Unexpected PRE_MIGRATION_BASELINE for: {subj}"


def test_single_wave_template_and_bootstrap_non_escalation():
    assert mfl.is_single_wave_template_or_bootstrap(
        "ci(governance): install WORLD-OF-METARANG unified zero-touch workflow",
        "ci-workflow-governance-defect",
        ".github/workflows/metarang-core.yml",
        "2026-12-08T10:00:00Z",
    ) is True
    assert mfl.is_single_wave_template_or_bootstrap(
        "feat(hub): bootstrap WORLD-OF-METARANG/task-hub v2.1.0",
        "auth-or-access-control",
        "worker/src/index.js",
        "2026-12-07T10:00:00Z",
    ) is True
    # Post-audit fresh defect in a chronologically new task must NOT be treated as pre-audit wave
    assert mfl.is_single_wave_template_or_bootstrap(
        "feat(auth): add new admin endpoint",
        "auth-or-access-control",
        "worker/src/index.js",
        "2026-12-21T10:00:00Z",
    ) is False


def test_granular_category_classification():
    assert mfl.normalize_finding_category({"title": "Unauthenticated GET /?test=1", "location": "worker.js"}) == "auth-or-access-control"
    assert mfl.normalize_finding_category({"title": "KV write quota exhaustion", "location": "rateLimiter.ts"}) == "dos-or-resource-exhaustion"
    assert mfl.normalize_finding_category({"title": "Unescaped microdata XSS", "location": "build-seo.mjs"}) == "xss-or-html-injection"
    assert mfl.normalize_finding_category({"title": "Missing security-gate in metarang-core.yml", "location": ".github/workflows/metarang-core.yml"}) == "ci-workflow-governance-defect"
