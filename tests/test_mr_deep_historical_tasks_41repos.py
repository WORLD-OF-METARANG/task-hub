import json
import pathlib
import re
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import deep_historical_tasks_auditor as auditor  # noqa: E402
import rebuild_ledgers  # noqa: E402


class TestMrDeepHistoricalTasks41Repos(unittest.TestCase):
    def test_flat_profiles_architecture_zero_unclaimed_subdirectory(self):
        profiles_dir = ROOT / "contributors" / "profiles"
        self.assertTrue(profiles_dir.is_dir())
        unclaimed_dir = profiles_dir / "unclaimed"
        self.assertFalse(unclaimed_dir.exists(), "contributors/profiles/unclaimed/ must be completely eliminated")

        # Verify no subdirectories remain inside contributors/profiles/
        subdirs = [p for p in profiles_dir.iterdir() if p.is_dir()]
        self.assertEqual(subdirs, [], f"Unexpected subdirectories in contributors/profiles/: {subdirs}")

        # Verify 1 file per contributor account matching ledger/contributors-xp.json
        cxp = json.loads((ROOT / "ledger" / "contributors-xp.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(cxp["total_contributors"], 20)
        for entry in cxp["contributors"]:
            rel = entry["profile_rel_path"]
            self.assertNotIn("/unclaimed/", rel)
            self.assertTrue((ROOT / rel).is_file(), f"Missing flat profile file: {rel}")

        # Verify distinct GitHub accounts are never merged
        logins = {c["github_login"] for c in cxp["contributors"]}
        self.assertIn("warchief98", logins)
        self.assertIn("warchief99", logins)
        self.assertIn("parsabr80", logins)
        self.assertIn("ParsaAbolhasani", logins)

    def test_flat_auto_claim_migration_removes_login_profile_and_binds_supervisor_reviews(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pdir = pathlib.Path(tmpdir)
            flat_file = pdir / "m6hdix.md"
            flat_file.write_text("# Unclaimed (@m6hdix)\n", encoding="utf-8")

            completions_doc = {
                "completions": [
                    {
                        "task_uid": "MR-TEST-CLAIM-01",
                        "target_repo": "app-reactjs",
                        "science_branch": "frontend-engineering",
                        "citizen_id": "HM-2000777",
                        "github": "m6hdix",
                        "pr_url": "https://github.com/WORLD-OF-METARANG/app-reactjs/pull/999",
                        "final_score": 1000.0,
                    }
                ]
            }
            hist_doc = {
                "deliveries": [
                    {
                        "delivery_uid": "HIST-AR-PR-0001",
                        "historical_task_uid": "HT-AR-0001",
                        "target_repo": "app-reactjs",
                        "github": "m6hdix",
                        "citizen_id": "PENDING_CITIZEN_ID",
                        "delivery_mode": "merged_pr",
                        "pr_number": 1,
                        "tier": "L2",
                        "base_xp": 350.0,
                        "delivery_multiplier": 1.0,
                        "awarded_xp": 350.0,
                    }
                ]
            }
            sup_doc = {
                "reviews": [
                    {
                        "review_uid": "SUP-AR-PR-0002-1",
                        "historical_task_uid": "HT-AR-0002",
                        "target_repo": "app-reactjs",
                        "pr_number": 2,
                        "reviewer_login": "m6hdix",
                        "citizen_id": "PENDING_CITIZEN_ID",
                        "role": "APPROVED_AND_MERGED",
                        "pr_base_xp": 700.0,
                        "bonus_pct": 20.0,
                        "awarded_xp": 140.0,
                        "status": "AWARDED_DEFECT_FREE",
                        "linked_incident_ids": [],
                    }
                ]
            }
            acc_doc = {"records": []}
            res = rebuild_ledgers.auto_claim_unclaimed_contributors(
                completions_doc,
                hist_doc,
                acc_doc,
                profiles_dir=tmpdir,
                supervisor_doc=sup_doc,
            )
            self.assertTrue(res["hist_changed"])
            self.assertTrue(res["sup_changed"])
            self.assertEqual(sup_doc["reviews"][0]["citizen_id"], "HM-2000777")
            self.assertFalse(flat_file.exists(), "Flat <login>.md profile must be deleted upon HM-ID binding")

            dual = rebuild_ledgers.compute_dual_ledger_stats(
                completions_doc, hist_doc, acc_doc, supervisor_doc=sup_doc
            )
            st = dual["contrib_stats"]["HM-2000777"]
            # Net XP = 1000 live + 350 hist + 140 supervisor (+20%) = 1490.0
            self.assertEqual(st["supervisor_xp"], 140.0)
            self.assertEqual(st["total_xp"], 1490.0)

    def test_revert_neutralization_and_mass_format_l1_cap(self):
        # Revert detection
        is_rev, shas, prs = auditor.detect_revert_target(
            'Revert "feat: broken checkout (#42)"',
            "This reverts commit a1b2c3d4e5f67890.",
        )
        self.assertTrue(is_rev)
        self.assertIn("a1b2c3d4e5f67890", shas)
        self.assertIn(42, prs)
        tier_rev, xp_rev = auditor.classify_tier(2500, 30, reverted_net_zero=True)
        self.assertEqual((tier_rev, xp_rev), ("REVERTED", 0.0))

        # Mass-format sweep detection & strict L1 cap (150 XP base)
        is_fmt = auditor.detect_mass_format_sweep(
            "chore: run prettier and eslint auto-format across codebase",
            ["style: normalize CRLF to LF whitespace"],
            [f"src/file_{i}.ts" for i in range(45)],
            additions=3200,
            deletions=3180,
        )
        self.assertTrue(is_fmt)
        tier_fmt, xp_fmt = auditor.classify_tier(6380, 45, mass_format_capped=is_fmt)
        self.assertEqual((tier_fmt, xp_fmt), ("L1", 150.0))

        # Functional feature PR should NOT be capped
        is_func = auditor.detect_mass_format_sweep(
            "feat(auth): implement OAuth2 SSO session middleware",
            ["feat: add JWT verifier and session store"],
            ["src/auth/sso.ts", "src/auth/jwt.ts", "tests/auth.test.ts"],
            additions=900,
            deletions=50,
        )
        self.assertFalse(is_func)

    def test_multi_author_pr_proportional_share_sum_equals_100(self):
        allocs = auditor.allocate_proportional_shares(
            {"alice": 733.0, "bob": 197.0, "carol": 70.0},
            pool_xp=1200.0,
        )
        self.assertEqual(len(allocs), 3)
        self.assertAlmostEqual(sum(a["share_pct"] for a in allocs), 100.0, places=2)
        self.assertAlmostEqual(sum(a["awarded_xp"] for a in allocs), 1200.0, places=1)

        # Verify every multi-author PR in committed ledger/historical-tasks-catalog.json
        cat = json.loads((ROOT / "ledger" / "historical-tasks-catalog.json").read_text(encoding="utf-8"))
        multi = [t for t in cat["tasks"] if t.get("is_multi_author")]
        self.assertGreaterEqual(len(multi), 10)
        for t in multi:
            pct_sum = round(sum(c["share_pct"] for c in t["contributors"]), 2)
            xp_sum = round(sum(c["awarded_xp"] for c in t["contributors"]), 1)
            self.assertAlmostEqual(pct_sum, 100.0, places=2, msg=f"Bad share sum on {t['historical_task_uid']}")
            self.assertAlmostEqual(xp_sum, t["effective_pool_xp"], places=1, msg=f"Bad XP sum on {t['historical_task_uid']}")

    def test_supervisor_arbiter_20pct_credit_and_zero_bonus_on_faulty_pr(self):
        faulty = {("web-nextjs", 4): ["INC-2026-WN-004", "INC-2026-WN-011"]}
        login_to_cid = {"hosseinqadiri": "HM-2000001", "theawmin": "HM-2000007"}

        # Faulty PR -> strictly 0 XP positive bonus
        denied = auditor.compute_supervisor_credits(
            repo_slug="web-nextjs",
            pr_number=4,
            base_xp=700.0,
            code_authors_lower={"warchief98"},
            approved_reviewers=["theAwmin"],
            merged_by="theAwmin",
            faulty_prs=faulty,
            login_to_cid=login_to_cid,
        )
        self.assertEqual(len(denied), 1)
        self.assertEqual(denied[0]["status"], "DENIED_FAULTY_PR")
        self.assertEqual(denied[0]["awarded_xp"], 0.0)
        self.assertEqual(denied[0]["bonus_pct"], 0.0)

        # Defect-free PR with 2 distinct human supervisors -> 20% total split evenly (10% + 10%)
        awarded = auditor.compute_supervisor_credits(
            repo_slug="web-nextjs",
            pr_number=81,
            base_xp=1200.0,
            code_authors_lower={"parsabr80"},
            approved_reviewers=["theAwmin"],
            merged_by="hosseinqadiri",
            faulty_prs=faulty,
            login_to_cid=login_to_cid,
        )
        self.assertEqual(len(awarded), 2)
        self.assertAlmostEqual(sum(r["bonus_pct"] for r in awarded), 20.0, places=2)
        self.assertAlmostEqual(sum(r["awarded_xp"] for r in awarded), 240.0, places=1)
        self.assertTrue(all(r["status"] == "AWARDED_DEFECT_FREE" for r in awarded))

        # Author reviewing/merging their own PR gets 0 supervisor credit
        self_merge = auditor.compute_supervisor_credits(
            repo_slug="web-nextjs",
            pr_number=99,
            base_xp=1200.0,
            code_authors_lower={"theawmin"},
            approved_reviewers=["theAwmin"],
            merged_by="theAwmin",
            faulty_prs=faulty,
            login_to_cid=login_to_cid,
        )
        self.assertEqual(self_merge, [])

        # Verify committed ledger/supervisor-reviews.json enforces 0 XP on PR #4 and +20% on defect-free PRs
        sup_doc = json.loads((ROOT / "ledger" / "supervisor-reviews.json").read_text(encoding="utf-8"))
        self.assertGreater(sup_doc["total_awarded_count"], 100)
        self.assertGreaterEqual(sup_doc["total_denied_faulty_count"], 1)
        wn_pr4 = [r for r in sup_doc["reviews"] if r["target_repo"] == "web-nextjs" and r["pr_number"] == 4]
        self.assertTrue(wn_pr4 and all(r["awarded_xp"] == 0.0 and r["status"] == "DENIED_FAULTY_PR" for r in wn_pr4))

    def test_historical_tasks_catalog_integrity_across_41_repos(self):
        cat = json.loads((ROOT / "ledger" / "historical-tasks-catalog.json").read_text(encoding="utf-8"))
        schema = json.loads((ROOT / "schema" / "historical-tasks-catalog.schema.json").read_text(encoding="utf-8"))
        for req in schema["required"]:
            self.assertIn(req, cat)
        self.assertEqual(cat["total_repositories_audited"], 41)
        self.assertEqual(len(cat["repositories_summary"]), 41)
        self.assertIn("multiverse-foundation", cat["repositories_summary"])
        self.assertIn("web-nextjs", cat["repositories_summary"])
        self.assertEqual(cat["total_historical_tasks"], len(cat["tasks"]))
        self.assertGreater(cat["total_historical_tasks"], 1000)

        inv_errors = auditor.validate_catalog_invariants(cat)
        self.assertEqual(inv_errors, [], f"Catalog invariant errors: {inv_errors[:5]}")

    def test_seven_language_readme_parity_and_flat_links(self):
        cxp = json.loads((ROOT / "ledger" / "contributors-xp.json").read_text(encoding="utf-8"))
        readme_files = [
            ROOT / "README.md",
            ROOT / "docs/i18n/README.fa.md",
            ROOT / "docs/i18n/README.ar.md",
            ROOT / "docs/i18n/README.ru.md",
            ROOT / "docs/i18n/README.zh.md",
            ROOT / "docs/i18n/README.tr.md",
            ROOT / "docs/i18n/README.ja.md",
        ]
        for rf in readme_files:
            txt = rf.read_text(encoding="utf-8")
            self.assertIn("<!-- METARANG-DOC-REV:", txt, f"Missing METARANG-DOC-REV in {rf}")
            self.assertNotIn("contributors/profiles/unclaimed/", txt, f"Stale unclaimed/ link in {rf}")
            # Ensure standalone ranking block exists cleanly once
            self.assertEqual(
                len(re.findall(r"(?m)^<!-- METARANG-DEVELOPER-RANKING:START -->$", txt)),
                1,
                f"Expected exactly 1 standalone ranking block in {rf}",
            )
            # Every contributor (claimed & unclaimed) must appear on every localized landing page
            for entry in cxp["contributors"]:
                self.assertIn(
                    f"contributors/profiles/{entry['profile_id']}.md",
                    txt,
                    f"Missing contributor {entry['profile_id']} in {rf}",
                )

    def test_contributors_master_7th_sheet_tab_payload_and_apps_script(self):
        sheet_doc = json.loads((ROOT / "ledger" / "contributors-master-sheet.json").read_text(encoding="utf-8"))
        expected_cols = [
            "rank",
            "profile_id_or_login",
            "citizen_id_status",
            "github_login",
            "career_tier",
            "repos_contributed_count",
            "live_tasks_count",
            "live_prs_count",
            "historical_tasks_count",
            "kpi_type",
            "kpi_score_100",
            "live_xp",
            "historical_verified_xp",
            "supervisor_arbiter_xp",
            "active_penalties_xp",
            "appeal_status",
            "net_total_xp",
            "profile_github_url",
            "updated_at_utc",
        ]
        self.assertEqual(sheet_doc["sheet_tab_name"], "Contributors_Master")
        self.assertEqual(sheet_doc["columns"], expected_cols)
        self.assertEqual(sheet_doc["total_rows"], len(sheet_doc["rows"]))
        self.assertGreaterEqual(sheet_doc["total_rows"], 20)
        for row in sheet_doc["rows"]:
            for col in expected_cols:
                self.assertIn(col, row)
            self.assertNotIn("/unclaimed/", row["profile_github_url"])
            expected_net = round(
                row["live_xp"] + row["historical_verified_xp"] + row["supervisor_arbiter_xp"] + row["active_penalties_xp"],
                1,
            )
            self.assertAlmostEqual(row["net_total_xp"], expected_net, places=1)

        contract = json.loads((ROOT / "schema" / "master-sheet-contract.json").read_text(encoding="utf-8"))
        contrib_tab = next(t for t in contract["tabs"] if t["sheet_name"] == "Contributors_Master")
        self.assertEqual(contrib_tab["headers"], expected_cols)
        self.assertEqual(contrib_tab["data_path"], "ledger/sheets/contributors_master.json")
        orch_txt = (ROOT / "scripts" / "sheets-modules" / "04_OrchestratorAndHealth.gs").read_text(encoding="utf-8")
        self.assertIn("syncAllMasterTabsDeclarative", orch_txt)
        self.assertIn("assertAuthorizedGovernanceActor_", orch_txt)


if __name__ == "__main__":
    unittest.main()
