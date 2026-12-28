"""Companion module slice_02 for mfl_parallel_engine.py."""
from __future__ import annotations

import re
from mfl_engine.slice_01 import PRE_AUDIT_WAVE_CUTOFF_ISO
PRE_MIGRATION_IMPORT_SUBJECT_RE = re.compile(
    r"(?:"
    r"^initial\s+(?:release|commit)\b|"
    r"^migrated\s+from\b|"
    r"^extract\s+unchanged\b|"
    r"^set\s+up\s+a\s+fresh\b|"
    r"^base\s+build\b|"
    r"^add\s+files\s+via\s+upload\b|"
    r"\bfiles\s+via\s+upload\b|"
    r"^add\s+new\s+files\b|"
    r"^add\s+files$|"
    r"^implement\s+go\s+api\s+and\s+next\.js\s+frontend\s+for\s+sso\b|"
    r"^update\s+and\s+rename\s+.+\.txt\s+to\s+.+\.sol\b"
    r")",
    re.IGNORECASE,
)

SINGLE_WAVE_BOOTSTRAP_SUBJECT_RE = re.compile(
    r"(?:"
    r"\bbootstrap\b|"
    r"\binitialize\b|"
    r"^feat\((?:hub|router|org|topology|graph|contracts|sdk|audit-engine|security|i18n|abi|seo-geo)\):|"
    r"^chore(?:\([a-z0-9_-]+\))?:\s*(?:bootstrap|snapshot|install)\b|"
    r"^ci\(governance\):\s*install\b|"
    r"^add\s+(?:core\s+functionality|initial\s+configuration)\b|"
    r"^revise\s+readme\.md\b"
    r")",
    re.IGNORECASE,
)

EXCLUDED_MIGRATION_BOOTSTRAP_MERGE_RE = re.compile(
    r"(?:"
    r"^Merge\s+pull\s+request\s+#\d+\b|"
    r"^Merge\s+(?:branch|remote-tracking\s+branch)\b|"
    r"^(?:Create|Add|Revise)\s+README\.md\b|"
    r"\bMR-AUDIT-02-REPO-BOOTSTRAP\b|"
    r"\bMR-README-00-INTEL-MESH\b|"
    r"\bMR-INFRA-(?:03-CI|07-CONTRACTS|10-MEDIA-BALE)\b|"
    r"\b(?:bootstrap|initialize|migrate)\b|"
    r"\barchive\s+8-branch\b|"
    r"^Add\s+(?:initial\s+configuration|core\s+functionality)\b|"
    r"^ci\((?:governance|core)\):\s*(?:install|sync)\b|"
    r"^(?:chore|feat)\(topology\):\s*(?:snapshot|analyze)\s+first\s+\d+\s+repos\b|"
    r"^feat\((?:contracts|sdk|graph)\):.*\(#1\)\s*$"
    r")",
    re.IGNORECASE,
)

def is_excluded_migration_bootstrap_or_merge_commit(subject: str) -> bool:
    """GAP-GOV-013: Exclude pure org-migration, initial repo-bootstrap/archive,
    merge commits, and initial README creation commits from personal author blame penalties.
    """
    sub = str(subject or "").strip()
    if not sub:
        return False
    return EXCLUDED_MIGRATION_BOOTSTRAP_MERGE_RE.search(sub) is not None

def is_pre_migration_or_bulk_import_commit(subject: str, loc: str = "") -> bool:
    """Detect wholesale legacy repo migration / initial monorepo import commits.

    Defects present in pre-existing legacy codebases imported during the
    iranpsc -> WORLD-OF-METARANG transfer are classified as PRE_MIGRATION_BASELINE
    so the importer is not falsely penalized with personal -XP.
    """
    sub = str(subject or "").strip()
    if not sub:
        return False
    return (
        PRE_MIGRATION_IMPORT_SUBJECT_RE.search(sub) is not None
        or is_excluded_migration_bootstrap_or_merge_commit(sub)
    )

def is_single_wave_template_or_bootstrap(
    subject: str, category: str, location: str, authored_at: str
) -> bool:
    """Rule 5 Enforcement: detect pre-audit single-wave template or initial scaffold rollouts.

    Identical template rollouts (e.g., metarang-core.yml across 35 repos) or
    founding bootstrap commits authored prior to AUDIT-v2026.12.19-R3 discovery
    count as non-escalating (1.0x) single-wave incidents rather than compounding
    1.5x -> 2.25x -> 3.5x across repositories.
    """
    sub = str(subject or "").strip()
    loc_low = str(location or "").lower()
    dt = str(authored_at or "").strip()
    is_pre_audit = (not dt) or (dt <= PRE_AUDIT_WAVE_CUTOFF_ISO)
    if not is_pre_audit:
        return False
    if category == "ci-workflow-governance-defect" or ".github/workflows/" in loc_low or "metarang-core.yml" in loc_low:
        return True
    if SINGLE_WAVE_BOOTSTRAP_SUBJECT_RE.search(sub):
        return True
    return False
