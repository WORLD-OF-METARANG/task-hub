"""Regression tests for 41/41 FORENSIC_DOSSIER.md clickable URLs, SEC-RT-02 permalink & idempotent backfill.

Task-UID: MR-STAGE1-CROSSREPO-ARBITER-TH04-AND-DOSSIER-LINKS
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

HUB_ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS_DIR = HUB_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from dispatch_forensic_bug_issues import (  # noqa: E402
    CANONICAL_DOSSIER_CATEGORY_BY_REPO,
    PARENT_TRACKER_MAP,
    build_bilingual_target_issue,
    format_source_anchor_links,
    load_canonical_dossier_index,
    resolve_clickable_dossier_url,
)
from repair_dispatched_issue_links import rewrite_forensic_issue_body  # noqa: E402

DOSSIER_URL_RE = re.compile(
    r"^https://github\.com/WORLD-OF-METARANG/audit-engine/blob/main/catalog/[a-z0-9-]+/[A-Za-z0-9._-]+/FORENSIC_DOSSIER\.md$"
)


def test_all_41_repo_registry_entries_have_valid_clickable_dossier_urls():
    reg = json.loads((HUB_ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
    repos = reg.get("repositories") or []
    assert len(repos) == 41

    url_map = load_canonical_dossier_index()
    assert len(CANONICAL_DOSSIER_CATEGORY_BY_REPO) == 41

    for r in repos:
        slug = r.get("name") or r.get("repo_slug")
        assert slug in url_map, f"Missing dossier URL for {slug}"
        url = url_map[slug]
        assert DOSSIER_URL_RE.match(url), f"Invalid clickable dossier URL for {slug}: {url}"


def test_sec_rt_02_dispatcher_and_backfill_emit_clickable_dossier_and_source_links():
    expected_dossier = (
        "https://github.com/WORLD-OF-METARANG/audit-engine/blob/main/"
        "catalog/architecture-topology/repo-topology/FORENSIC_DOSSIER.md"
    )
    assert resolve_clickable_dossier_url("repo-topology") == expected_dossier

    anchor_md = format_source_anchor_links("repo-topology", "scripts/analyze_snapshots.py:9-17, 93, 117")
    assert "https://github.com/WORLD-OF-METARANG/repo-topology/blob/main/scripts/analyze_snapshots.py#L9-L17" in anchor_md
    assert "https://github.com/WORLD-OF-METARANG/repo-topology/blob/main/scripts/analyze_snapshots.py#L93" in anchor_md
    assert "https://github.com/WORLD-OF-METARANG/repo-topology/blob/main/scripts/analyze_snapshots.py#L117" in anchor_md

    built = build_bilingual_target_issue(
        {
            "task_uid": "MR-FIX-REPOTO-SEC-RT-02",
            "finding_id": "SEC-RT-02",
            "target_repo": "repo-topology",
            "sub_repo": "WORLD-OF-METARANG/repo-topology",
            "severity": "HIGH",
            "location": "scripts/analyze_snapshots.py:9-17, 93, 117",
            "dossier_ref": "WORLD-OF-METARANG/audit-engine/catalog/architecture-topology/repo-topology/FORENSIC_DOSSIER.md",
            "summary_en": "Edge ID generation calls hashlib.sha1(...).",
        },
        PARENT_TRACKER_MAP["repo-topology"],
    )
    assert expected_dossier in built["body"]
    assert "`WORLD-OF-METARANG/audit-engine/catalog/" not in built["body"]
    assert "https://github.com/WORLD-OF-METARANG/repo-topology/blob/main/scripts/analyze_snapshots.py#L9-L17" in built["body"]


def test_repair_dispatched_issue_links_is_idempotent_on_sec_rt_02():
    old_body = "\n".join([
        "- **Forensic Anchor (`file:line`):** `scripts/analyze_snapshots.py:9-17, 93, 117`",
        "- **Forensic Dossier:** `WORLD-OF-METARANG/audit-engine/catalog/architecture-topology/repo-topology/FORENSIC_DOSSIER.md`",
        "",
        "جزئیات فنی و شواهد کامل در پرونده جرم‌شناسی `WORLD-OF-METARANG/audit-engine/catalog/architecture-topology/repo-topology/FORENSIC_DOSSIER.md` ثبت شده است.",
    ])

    new_body, changed = rewrite_forensic_issue_body(old_body, "repo-topology")
    assert changed is True
    assert "`WORLD-OF-METARANG/audit-engine/catalog/" not in new_body
    assert (
        "https://github.com/WORLD-OF-METARANG/audit-engine/blob/main/"
        "catalog/architecture-topology/repo-topology/FORENSIC_DOSSIER.md"
    ) in new_body
    assert (
        "https://github.com/WORLD-OF-METARANG/repo-topology/blob/main/"
        "scripts/analyze_snapshots.py#L9-L17"
    ) in new_body

    # Second pass must be an exact no-op (idempotent)
    second_body, changed_again = rewrite_forensic_issue_body(new_body, "repo-topology")
    assert changed_again is False
    assert second_body == new_body
