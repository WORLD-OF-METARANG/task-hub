import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import enforce_issue_taxonomy_labels  # noqa: E402
import rebuild_ledgers  # noqa: E402
import sync_master_sheets_ledgers  # noqa: E402


class TestMrGovOpsHarden01(unittest.TestCase):
    def test_fix2_user_agent_header_sent_on_xp_callback(self):
        captured = {}

        class FakeResp:
            status = 200

            def read(self):
                return b'{"ok":true}'

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def fake_urlopen(req, timeout=15):
            captured["headers"] = dict(req.header_items())
            return FakeResp()

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = rebuild_ledgers.post_signed_xp_award_callback(
                {"delivery_id": "shared-sdk:pr-5:MR-README-01-WAVE1", "repo_slug": "shared-sdk"},
                "https://router.metarang.com/api/xp-award",
                "unit-test-secret",
            )
        self.assertTrue(res["ok"])
        ua = captured["headers"].get("User-agent") or captured["headers"].get("User-Agent")
        self.assertEqual(ua, "MetaRang-Governance-Engine/2.3 (+https://github.com/WORLD-OF-METARANG/task-hub)")

    def test_fix2_all_active_repos_resolve_to_canonical_bilingual_science_branch(self):
        reg = json.loads((ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
        repos = reg.get("repositories", [])
        self.assertGreaterEqual(len(repos), 40)
        for repo in repos:
            slug = repo["name"]
            br = repo["science_branch"]
            self.assertIn(br, rebuild_ledgers.CANONICAL_BRANCH_TITLES, f"Missing canonical title for {slug} ({br})")
            meta = rebuild_ledgers.CANONICAL_BRANCH_TITLES[br]
            self.assertNotEqual(meta["fa"], br)
            self.assertNotEqual(meta["en"], br)
        shared_sdk = next(r for r in repos if r["name"] == "shared-sdk")
        self.assertEqual(shared_sdk["science_branch"], "shared-client-runtime-sdk")
        self.assertNotIn("DevSecOps", rebuild_ledgers.CANONICAL_BRANCH_TITLES[shared_sdk["science_branch"]]["fa"])

    def test_fix3_deterministic_taxonomy_label_inference(self):
        reg = enforce_issue_taxonomy_labels.load_repo_registry()
        plan = enforce_issue_taxonomy_labels.infer_issue_taxonomy_labels(
            {
                "number": 98,
                "state": "open",
                "title": "[MR-README-01-WAVE1] اجرای موج 1 اتوماسیون ۷ زبانه README.md (12 مخزن) | رزومه بین الملل متن باز",
                "body": '<!-- METARANG-HUB-META {"task_uid":"MR-README-01-WAVE1","target_repo":"audit-engine","shared_repos":"ALL-40-REPOS","tier":"L4-architect"} -->',
                "labels": [],
                "assignees": [{"login": "hosseinqadiri"}],
            },
            reg,
        )
        for expected in (
            "domain:devops",
            "target:audit-engine",
            "tier:L4-architect",
            "track:open-source",
            "tech:aligned",
            "stage:in-progress",
            "cross:multi-repo",
        ):
            self.assertIn(expected, plan["desired_labels"])

        closed_plan = enforce_issue_taxonomy_labels.infer_issue_taxonomy_labels(
            {
                "number": 102,
                "state": "closed",
                "title": "[MR-XP-BALE-NOTIFY-01] اعلان XP بله | رزومه بین الملل متن باز",
                "body": '<!-- METARANG-HUB-META {"task_uid":"MR-XP-BALE-NOTIFY-01","target_repo":"task-hub","shared_repos":"github-bale-router","tier":"L4-architect"} -->',
                "labels": [{"name": "stage:in-progress"}],
                "assignees": [{"login": "hosseinqadiri"}],
            },
            reg,
        )
        self.assertIn("stage:completed", closed_plan["labels_to_add"])
        self.assertIn("stage:in-progress", closed_plan["labels_to_remove"])
        self.assertIn("cross:dual-repo", closed_plan["desired_labels"])

    def test_fix4_sheets_22col_lock_social_preservation_and_dynamic_repo_parity(self):
        contract_text = (ROOT / "schema/master-sheet-contract.json").read_text(encoding="utf-8")
        # Exact 22-column lock & SHEET_PUBLISH_LOCKED + columns P..U preservation
        self.assertIn("SHEET_PUBLISH_LOCKED", contract_text)
        self.assertIn("SOCIAL_6COL_EXCEPTION", contract_text)
        for col_name in (
            "canonical_id",
            "linkedin_status_url",
            "medium_substack_url",
            "instagram_status_url",
            "portal_news_url",
            "youtube_status_url",
            "metaverse_university_url",
            "synced_at_utc",
        ):
            self.assertIn(f'"{col_name}"', contract_text)
        for tab_name in (
            "Discussions_Queue",
            "Repo_Registry",
            "Dashboard_Summary",
            "Issues_Queue",
            "Repo_Readmes_Master",
            "Org_Audit_Snapshots",
        ):
            self.assertIn(f'"{tab_name}"', contract_text)
        self.assertEqual(len(list((ROOT / "scripts/sheets-modules").glob("*.gs"))), 5)

        # Verify dynamic N-repo canonical report + backward-compatible org-40-repo alias
        reg = json.loads((ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
        expected_n = len(reg["repositories"])
        rep = json.loads((ROOT / "ledger/org-repo-audit-report.json").read_text(encoding="utf-8"))
        rep_compat = json.loads((ROOT / "ledger/org-40-repo-audit-report.json").read_text(encoding="utf-8"))
        self.assertEqual(rep["audit_version"], "AUDIT-v2026.12.19-R3")
        self.assertEqual(rep["total_repositories"], expected_n)
        self.assertEqual(len(rep["repositories"]), expected_n)
        self.assertEqual(rep_compat["total_repositories"], expected_n)
        by_slug = {r["repo_slug"]: r for r in rep["repositories"]}
        self.assertIn("audit-engine", by_slug)
        self.assertEqual(by_slug["audit-engine"]["repo_id"], "REPO-040")
        self.assertEqual(by_slug["shared-sdk"]["locales_synced"], "7/7 SYNCED")

        # Verify zero generic boilerplate & COMPLETED sync on #129 (MR-XP-BALE-NOTIFY-01) and #125 (MR-README-01-WAVE1)
        q_doc = json.loads((ROOT / "ledger/discussions-publication-queue.json").read_text(encoding="utf-8"))
        by_cid = {it["canonicalId"]: it for it in q_doc["items"]}
        for cid in ("TASK:MR-XP-BALE-NOTIFY-01", "TASK:MR-README-01-WAVE1"):
            item = by_cid[cid]
            self.assertFalse(sync_master_sheets_ledgers.is_boilerplate_item(item), f"Boilerplate still found in {cid}")
            self.assertEqual(item["badgePrefix"], "COMPLETED")
            self.assertEqual(item["citizenId"], "HM-2000001")
            self.assertEqual(item["specialistGithub"], "hosseinqadiri")
            self.assertGreater(float(item["finalXp"]), 0)
            self.assertGreaterEqual(sync_master_sheets_ledgers.count_pure_prose_words(item["summaryEn"]), 351)
            self.assertGreaterEqual(sync_master_sheets_ledgers.count_pure_prose_words(item["summaryFa"]), 351)


if __name__ == "__main__":
    unittest.main()
