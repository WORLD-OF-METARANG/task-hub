import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import deep_historical_tasks_auditor as auditor  # noqa: E402


def _make_pr(
    number: int,
    base_ref: str,
    head_ref: str,
    merged_at: str,
    merge_oid: str,
    author: str,
    merged_by: str,
    commits: list[dict],
    title: str | None = None,
    has_next_page: bool = False,
) -> dict:
    return {
        "number": number,
        "title": title or f"PR #{number}",
        "url": f"https://github.com/WORLD-OF-METARANG/sample/pull/{number}",
        "baseRefName": base_ref,
        "headRefName": head_ref,
        "mergedAt": merged_at,
        "additions": sum(c.get("additions", 10) for c in commits),
        "deletions": sum(c.get("deletions", 2) for c in commits),
        "changedFiles": max(1, len(commits)),
        "mergeCommit": {"oid": merge_oid},
        "author": {"login": author},
        "mergedBy": {"login": merged_by},
        "reviews": {"nodes": []},
        "files": {"nodes": []},
        "commits": {
            "totalCount": len(commits),
            "pageInfo": {"hasNextPage": has_next_page, "endCursor": None},
            "nodes": [{"commit": c} for c in commits],
        },
    }


def _make_commit(
    oid: str,
    headline: str,
    login: str,
    name: str | None = None,
    email: str | None = None,
    additions: int = 50,
    deletions: int = 10,
    parents_count: int = 1,
    body: str = "",
) -> dict:
    return {
        "oid": oid,
        "messageHeadline": headline,
        "messageBody": body,
        "additions": additions,
        "deletions": deletions,
        "changedFilesIfAvailable": 2,
        "authoredDate": "2026-11-01T10:00:00Z",
        "parents": {"totalCount": parents_count},
        "author": {
            "name": name or login,
            "email": email or f"{login}@example.org",
            "user": {"login": login},
        },
        "committer": {
            "name": "GitHub",
            "email": "noreply@github.com",
            "user": {"login": "web-flow"},
        },
    }


class TestFullMainAncestryContributors(unittest.TestCase):
    def test_second_parent_gitflow_feature_dev_main_recovery_and_exclusions(self):
        # PR #10: feature/a -> dev, merged into main via regular merge (merge_oid in reachable_shas, NOT first-parent)
        c10 = _make_commit("sha10a", "feat: spatial grid", "specialistA")
        pr10 = _make_pr(10, "dev", "feature/a", "2026-10-01T10:00:00Z", "m10", "specialistA", "specialistA", [c10])

        # PR #11: feature/b -> dev, squash-promoted into main via umbrella PR #20 (m11 inside PR #20 commits)
        c11 = _make_commit("sha11a", "feat: polygon layer", "specialistB")
        pr11 = _make_pr(11, "dev", "feature/b", "2026-10-02T10:00:00Z", "m11", "specialistB", "specialistB", [c11])

        # PR #12: feature/unmerged -> dev, NEVER promoted to main -> must stay EXCLUDED
        c12 = _make_commit("sha12a", "feat: experimental minimap", "devOnlyUser")
        pr12 = _make_pr(12, "dev", "feature/unmerged", "2026-10-03T10:00:00Z", "m12", "devOnlyUser", "devOnlyUser", [c12])

        # PR #13: main -> dev reverse sync -> must stay EXCLUDED
        c13 = _make_commit("sha13a", "Merge main into dev", "leadMerger")
        pr13 = _make_pr(13, "dev", "main", "2026-10-03T11:00:00Z", "m13", "leadMerger", "leadMerger", [c13], title="Merge main to dev")

        # PR #14: feature/live -> staging, promoted ONLY by live-credited PR #30 -> excluded from historical double-count
        c14 = _make_commit("sha14a", "feat: seo registry", "liveDev")
        pr14 = _make_pr(14, "staging", "feature/live", "2026-10-04T10:00:00Z", "m14", "liveDev", "liveDev", [c14])

        # PR #15: feature/rewritten -> develop, SHA rewritten by git filter-repo, matched by pr_ref_shas[15]
        c15 = _make_commit("sha15old", "fix: oauth return", "rewriteDev")
        pr15 = _make_pr(15, "develop", "feature/rewritten", "2026-10-05T10:00:00Z", "m15old", "rewriteDev", "rewriteDev", [c15])

        # PR #16: feature/patch -> release/1.0, matched by stable patch-id on main
        c16 = _make_commit("sha16a", "fix: patch-id landed", "patchDev")
        pr16 = _make_pr(16, "release/1.0", "feature/patch", "2026-10-06T10:00:00Z", "m16", "patchDev", "patchDev", [c16])

        # PR #20: umbrella dev -> main promotion PR merged by leadArbiter (contains m10, m11, plus net-new commit)
        pr20 = _make_pr(
            20,
            "main",
            "dev",
            "2026-10-07T10:00:00Z",
            "m20",
            "leadArbiter",
            "leadArbiter",
            [
                _make_commit("m10", "Merge pull request #10 from org/feature/a", "specialistA", parents_count=2),
                _make_commit("m11", "feat: polygon layer (#11)", "specialistB"),
                _make_commit("sha20new", "chore: bump release version", "leadArbiter"),
            ],
            title="Develop to main",
        )

        # PR #30: live-credited staging -> main PR (in live_pr_set)
        pr30 = _make_pr(
            30,
            "main",
            "staging",
            "2026-10-08T10:00:00Z",
            "m30",
            "liveDev",
            "leadArbiter",
            [_make_commit("m14", "feat: seo registry (#14)", "liveDev")],
        )

        cls = auditor.classify_landed_prs(
            all_merged_prs=[pr10, pr11, pr12, pr13, pr14, pr15, pr16, pr20, pr30],
            default_branch="main",
            reachable_shas={"m10", "sha10a", "m20", "m30", "m15rewritten"},
            pr_ref_shas={15: ["m15rewritten"]},
            live_pr_set={30},
            repo_slug="sample",
            commit_stats={},
            files_by_sha={},
            main_patch_ids={"pid-16": "main-sha-16"},
            pr_patch_ids={16: "pid-16"},
        )

        landed_nums = set(cls["pr_by_number"].keys())
        self.assertEqual(landed_nums, {10, 11, 15, 16, 20, 30})
        self.assertEqual(cls["landing_mode"][10], "GITFLOW_ANCESTRY")
        self.assertEqual(cls["landing_mode"][11], "SQUASH_PROMOTED_UMBRELLA")
        self.assertEqual(cls["landing_mode"][15], "GITFLOW_REWRITTEN_REF")
        self.assertEqual(cls["landing_mode"][16], "PATCH_ID_MATCH")
        self.assertEqual(cls["unmerged_non_main_excluded"], [12])
        self.assertEqual(cls["reverse_sync_excluded"], [13])
        self.assertEqual(cls["live_umbrella_covered"], [14])
        # Umbrella release merger recorded as supervisor candidate on promoted underlying PRs
        self.assertIn("leadArbiter", cls["promoting_umbrella_mergers"][10])
        self.assertIn("leadArbiter", cls["promoting_umbrella_mergers"][11])
        # Chronological ordering places underlying PRs #10 and #11 before umbrella PR #20
        ordered_nums = [p["number"] for p in cls["ordered_prs"]]
        self.assertLess(ordered_nums.index(10), ordered_nums.index(20))
        self.assertLess(ordered_nums.index(11), ordered_nums.index(20))

    def test_umbrella_pr_zero_double_counting_deduplication(self):
        credited_shas = {"sha10a", "m10", "sha11a", "m11"}
        credited_prs = {10, 11}

        # Pure umbrella PR: 100% of commits belong to already-credited PRs #10 & #11
        pure_commits = [
            _make_commit("sha10a", "feat: spatial grid", "specialistA"),
            _make_commit("m11", "feat: polygon layer (#11)", "specialistB"),
        ]
        net_new_pure, already_pure = auditor.deduplicate_umbrella_pr_commits(20, pure_commits, credited_shas, credited_prs)
        self.assertEqual(net_new_pure, [])
        self.assertEqual(len(already_pure), 2)

        # Partial umbrella PR: 2 already-credited commits + 1 net-new commit directly on dev
        partial_commits = pure_commits + [_make_commit("sha20new", "fix: release hotfix", "releaseMgr")]
        net_new_part, already_part = auditor.deduplicate_umbrella_pr_commits(21, partial_commits, credited_shas, credited_prs)
        self.assertEqual([c["oid"] for c in net_new_part], ["sha20new"])
        self.assertEqual(len(already_part), 2)

    def test_over_50_commit_hydration_and_coauthor_committer_resolution(self):
        # Hydrate PR with >50 commits from commit_stats
        pr = _make_pr(1, "main", "gRPC", "2026-01-01T00:00:00Z", "m1", "SiyamakSaadatpour", "theAwmin", [
            _make_commit("c1", "init", "DreamFaver", additions=1000, deletions=0),
        ], has_next_page=True)
        rest_extra = [
            {
                "sha": "c1",
                "commit": {"message": "init", "author": {"name": "DreamFaver", "email": "d@ex.org", "date": "2026-01-01"}},
                "parents": [{"sha": "p0"}],
                "author": {"login": "DreamFaver"},
                "committer": {"login": "DreamFaver"},
            },
            {
                "sha": "c51",
                "commit": {"message": "Add Arabic Font", "author": {"name": "siyamak_unity", "email": "ssaadatpur@gmail.com", "date": "2026-01-02"}},
                "parents": [{"sha": "c50"}],
                "author": {"login": "SiyamakSaadatpour"},
                "committer": {"login": "SiyamakSaadatpour"},
            },
        ]
        commit_stats = {
            "c51": {
                "oid": "c51",
                "additions": 420,
                "deletions": 80,
                "changed_files": 7,
                "login": "SiyamakSaadatpour",
                "author_name": "siyamak_unity",
                "author_email": "ssaadatpur@gmail.com",
            }
        }
        hydrated = auditor.hydrate_pr_commits(
            pr,
            "world-3d-client",
            commit_stats=commit_stats,
            files_by_sha={"c51": ["Assets/Font.cs"]},
            extra_commits_fetcher=lambda _r, _n: rest_extra,
        )
        by_oid = {c["oid"]: c for c in hydrated}
        self.assertIn("c51", by_oid)
        self.assertEqual(by_oid["c51"]["additions"], 420)
        self.assertEqual(by_oid["c51"]["deletions"], 80)
        self.assertEqual(by_oid["c51"]["changedFilesIfAvailable"], 7)

        # Co-authored-by & distinct committer on bot-authored commit
        email_map = {"alice@ex.org": "aliceDev", "bob@ex.org": "bobDev"}
        actors_co = auditor.resolve_commit_human_actors(
            gh_login="aliceDev",
            author_name="Alice",
            author_email="alice@ex.org",
            body="feat: pair work\n\nCo-authored-by: Bob <bob@ex.org>\nCo-authored-by: Cursor <cursoragent@cursor.com>",
            unambiguous_email_to_login=email_map,
        )
        self.assertEqual(actors_co, ["aliceDev", "bobDev"])

        # Bot primary author with human Co-authored-by recovers human
        actors_bot_co = auditor.resolve_commit_human_actors(
            gh_login="cursoragent",
            author_name="Cursor Agent",
            author_email="cursoragent@cursor.com",
            body="Co-authored-by: Bob <bob@ex.org>",
            unambiguous_email_to_login=email_map,
        )
        self.assertEqual(actors_bot_co, ["bobDev"])

        # Bot primary author with no co-author and distinct human committer recovers human committer (but ignores web-flow)
        actors_bot_comm = auditor.resolve_commit_human_actors(
            gh_login="cursoragent",
            author_name="Cursor Agent",
            author_email="cursoragent@cursor.com",
            body="",
            unambiguous_email_to_login=email_map,
            committer_login="bobDev",
            committer_name="Bob",
            committer_email="bob@ex.org",
        )
        self.assertEqual(actors_bot_comm, ["bobDev"])

        actors_bot_webflow = auditor.resolve_commit_human_actors(
            gh_login="cursoragent",
            author_name="Cursor Agent",
            author_email="cursoragent@cursor.com",
            body="",
            unambiguous_email_to_login=email_map,
            committer_login="web-flow",
            committer_name="GitHub",
            committer_email="noreply@github.com",
        )
        self.assertEqual(actors_bot_webflow, [])

    def test_reconcile_repo_contributors_detects_omissions_and_filters_placeholder_bots(self):
        # Simulate GitHub Actions <your-email@example.com> mapped to unrelated external user `renoschubert`
        commit_stats = {
            "bot1": {"oid": "bot1", "login": "renoschubert", "author_name": "GitHub Actions", "author_email": "your-email@example.com"},
            "hum1": {"oid": "hum1", "login": "realDev", "author_name": "Real Dev", "author_email": "real@ex.org"},
        }
        contributors_rest = [
            {"login": "renoschubert", "type": "User", "contributions": 63},
            {"login": "realDev", "type": "User", "contributions": 5},
            {"login": "dependabot[bot]", "type": "Bot", "contributions": 1},
        ]
        all_commits = [
            {
                "sha": "hum1",
                "parents": ["p0"],
                "subject": "feat: add core endpoint",
                "body": "",
                "author_name": "Real Dev",
                "author_email": "real@ex.org",
                "committer_name": "Real Dev",
                "committer_email": "real@ex.org",
            }
        ]

        # When realDev is missing from tasks -> MUST report MISSING_CONTRIBUTORS
        rec_missing = auditor.reconcile_repo_contributors(
            repo_slug="shop-3d-api",
            contributors_rest=contributors_rest,
            all_commits=all_commits,
            commit_stats=commit_stats,
            unambiguous_email_map={"real@ex.org": "realDev"},
            known_logins_by_low={"realdev": "realDev"},
            tasks=[],
            supervisor_reviews=[],
            live_repo_authors=set(),
        )
        self.assertEqual(rec_missing["status"], "MISSING_CONTRIBUTORS")
        self.assertEqual(rec_missing["missing_human_contributors"], ["realDev"])

        # When realDev is credited -> COMPLETE, and renoschubert + dependabot[bot] are documented as excluded bots
        rec_ok = auditor.reconcile_repo_contributors(
            repo_slug="shop-3d-api",
            contributors_rest=contributors_rest,
            all_commits=all_commits,
            commit_stats=commit_stats,
            unambiguous_email_map={"real@ex.org": "realDev"},
            known_logins_by_low={"realdev": "realDev"},
            tasks=[{"contributors": [{"github": "realDev"}]}],
            supervisor_reviews=[],
            live_repo_authors=set(),
        )
        self.assertEqual(rec_ok["status"], "COMPLETE")
        self.assertEqual(rec_ok["missing_human_contributors"], [])
        self.assertTrue(any("renoschubert" in x for x in rec_ok["bot_or_placeholder_excluded"]))

    def test_committed_41_repo_ledgers_zero_missing_main_contributors_and_flat_profiles(self):
        reg = json.loads((ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
        active_repos = [
            r["name"]
            for r in reg.get("repositories", [])
            if str(r.get("migration_status") or "active").lower() != "archived"
        ]
        n_active = len(active_repos)

        cat = json.loads((ROOT / "ledger/historical-tasks-catalog.json").read_text(encoding="utf-8"))
        cxp = json.loads((ROOT / "ledger/contributors-xp.json").read_text(encoding="utf-8"))
        sheet = json.loads((ROOT / "ledger/contributors-master-sheet.json").read_text(encoding="utf-8"))
        lb_text = (ROOT / "contributors/LEADERBOARD.md").read_text(encoding="utf-8")

        self.assertEqual(cat["total_repositories_audited"], n_active)
        self.assertEqual(len(cat["repositories_summary"]), n_active)
        self.assertEqual(auditor.validate_catalog_invariants(cat), [])

        # Every active repository MUST have COMPLETE contributor reconciliation with zero missing origin/main humans
        all_reconciled_humans: set[str] = set()
        for slug in active_repos:
            rs = cat["repositories_summary"][slug]
            rec = rs.get("contributor_reconciliation") or {}
            self.assertEqual(
                rec.get("status"),
                "COMPLETE",
                f"Incomplete contributor reconciliation on {slug}: missing={rec.get('missing_human_contributors')}",
            )
            self.assertEqual(rec.get("missing_human_contributors"), [], f"Missing contributors on {slug}")
            for h in rec.get("credited_human_contributors") or []:
                all_reconciled_humans.add(h.lower())

        # Every reconciled human contributor across all N active repos MUST have an active flat profile,
        # appear in contributors-xp.json, contributors-master-sheet.json, LEADERBOARD.md, and all 7 READMEs
        cxp_by_low = {c["github_login"].lower(): c for c in cxp["contributors"]}
        sheet_by_low = {r["github_login"].lower(): r for r in sheet["rows"]}

        readme_texts = [
            (ROOT / p).read_text(encoding="utf-8")
            for p in (
                "README.md",
                "docs/i18n/README.fa.md",
                "docs/i18n/README.ar.md",
                "docs/i18n/README.ru.md",
                "docs/i18n/README.zh.md",
                "docs/i18n/README.tr.md",
                "docs/i18n/README.ja.md",
            )
        ]

        for h_low in sorted(all_reconciled_humans):
            self.assertIn(h_low, cxp_by_low, f"Reconciled contributor '{h_low}' missing from contributors-xp.json")
            self.assertIn(h_low, sheet_by_low, f"Reconciled contributor '{h_low}' missing from contributors-master-sheet.json")
            entry = cxp_by_low[h_low]
            rel_path = entry["profile_rel_path"]
            self.assertNotIn("/unclaimed/", rel_path)
            self.assertTrue((ROOT / rel_path).is_file(), f"Missing flat profile for {entry['github_login']}: {rel_path}")
            self.assertIn(f"@{entry['github_login']}", lb_text)
            for idx, rtxt in enumerate(readme_texts):
                self.assertIn(f"contributors/profiles/{entry['profile_id']}.md", rtxt, f"Missing {entry['profile_id']} in README #{idx}")

        # Explicit specialist verification for GitFlow / non-first-parent / rewritten-SHA recovery
        self.assertGreaterEqual(cxp_by_low["siyamaksaadatpour"]["historical_verified_xp"], 100.0)
        self.assertGreaterEqual(cxp_by_low["alizadeh1999"]["historical_verified_xp"], 1200.0)
        self.assertGreaterEqual(cxp_by_low["ali0011k"]["historical_tasks_count"], 2)
        self.assertGreaterEqual(cxp_by_low["mraura-dev"]["historical_tasks_count"], 25)
        self.assertGreaterEqual(cat["repositories_summary"]["sso-core"]["gitflow_prs_recovered"], 10)
        self.assertGreaterEqual(cat["repositories_summary"]["core-microservices"]["gitflow_prs_recovered"], 10)
        self.assertGreaterEqual(cat["repositories_summary"]["geo-maps"]["gitflow_prs_recovered"], 1)
        # Unmerged dev PRs #13/#14 on world-3d-client (@benyamindeveloper) remain excluded until merged into origin/main
        self.assertIn(13, cat["repositories_summary"]["world-3d-client"]["unmerged_non_main_prs_excluded"])
        self.assertIn(14, cat["repositories_summary"]["world-3d-client"]["unmerged_non_main_prs_excluded"])


if __name__ == "__main__":
    unittest.main()
