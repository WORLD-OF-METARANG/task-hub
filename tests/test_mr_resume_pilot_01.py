import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import dispatch_forensic_bug_issues  # noqa: E402
import rebuild_ledgers  # noqa: E402
import send_pilot_historical_bale_cards  # noqa: E402


class TestMrResumePilot01(unittest.TestCase):
    def test_four_tier_and_50pct_direct_push_math(self):
        expected = [("L1", 150.0), ("L2", 350.0), ("L3", 700.0), ("L4", 1200.0)]
        for tier, base in expected:
            b_pr, m_pr, a_pr = rebuild_ledgers.compute_historical_award(tier, "merged_pr")
            self.assertEqual((b_pr, m_pr, a_pr), (base, 1.0, base))
            b_dp, m_dp, a_dp = rebuild_ledgers.compute_historical_award(tier, "direct_push")
            self.assertEqual((b_dp, m_dp, a_dp), (base, 0.5, round(base * 0.5, 1)))

        # Verify real ledger/historical-deliveries.json enforces explicit 50% dual numbers on direct pushes
        hist = json.loads((ROOT / "ledger/historical-deliveries.json").read_text(encoding="utf-8"))
        self.assertGreater(len(hist["deliveries"]), 200)
        dp_items = [d for d in hist["deliveries"] if d["delivery_mode"] == "direct_push"]
        self.assertGreater(len(dp_items), 100)
        for d in dp_items[:20]:
            self.assertEqual(d["delivery_multiplier"], 0.5)
            self.assertEqual(d["awarded_xp"], round(d["base_xp"] * 0.5, 1))
            self.assertIn("50% of", d["xp_formula_en"])
            self.assertIn("Direct Push", d["xp_formula_en"])
            self.assertIn("۵۰٪ از", d["xp_formula_fa"])

    def test_zero_double_counting_against_verified_completions(self):
        # Even if a historical delivery duplicates a PR already in verified-completions.json, it MUST be skipped
        live_doc = {
            "completions": [
                {
                    "task_uid": "MR-NEXT-QA-01",
                    "target_repo": "web-nextjs",
                    "science_branch": "frontend-engineering",
                    "citizen_id": "HM-2000007",
                    "github": "theAwmin",
                    "pr_url": "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/221",
                    "final_score": 2356.0,
                }
            ]
        }
        hist_doc = {
            "deliveries": [
                {
                    "delivery_uid": "HIST-DUP-221",
                    "target_repo": "web-nextjs",
                    "science_branch": "frontend-engineering",
                    "citizen_id": "HM-2000007",
                    "github": "theAwmin",
                    "delivery_mode": "merged_pr",
                    "pr_number": 221,
                    "pr_url": "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/221",
                    "tier": "L4",
                    "base_xp": 1200.0,
                    "delivery_multiplier": 1.0,
                    "awarded_xp": 1200.0,
                },
                {
                    "delivery_uid": "HIST-UNIQUE-218",
                    "target_repo": "web-nextjs",
                    "science_branch": "frontend-engineering",
                    "citizen_id": "HM-2000007",
                    "github": "theAwmin",
                    "delivery_mode": "merged_pr",
                    "pr_number": 218,
                    "pr_url": "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/218",
                    "tier": "L3",
                    "base_xp": 700.0,
                    "delivery_multiplier": 1.0,
                    "awarded_xp": 700.0,
                },
            ]
        }
        res = rebuild_ledgers.compute_dual_ledger_stats(live_doc, hist_doc, {"records": []})
        self.assertEqual(res["deduplicated_historical_count"], 1)
        st = res["contrib_stats"]["HM-2000007"]
        self.assertEqual(st["live_xp"], 2356.0)
        self.assertEqual(st["historical_xp"], 700.0)
        self.assertEqual(st["total_xp"], 3056.0)

        # Also assert PRs #221 and #227 are absent from committed ledger/historical-deliveries.json
        real_hist = json.loads((ROOT / "ledger/historical-deliveries.json").read_text(encoding="utf-8"))
        pr_nums = {d.get("pr_number") for d in real_hist["deliveries"] if d.get("target_repo") == "web-nextjs"}
        self.assertNotIn(221, pr_nums)
        self.assertNotIn(227, pr_nums)

    def test_negative_net_balance_no_zero_floor_and_green_red_mathjax_formatting(self):
        self.assertEqual(
            rebuild_ledgers.format_xp_mathjax(350.0),
            "$\\color{#16a34a}{\\textbf{+350.0\\ XP}}$",
        )
        self.assertEqual(
            rebuild_ledgers.format_xp_mathjax(-400.0),
            "$\\color{#dc2626}{\\textbf{-400.0\\ XP}}$",
        )
        self.assertEqual(
            rebuild_ledgers.format_xp_mathjax(-225.0),
            "$\\color{#dc2626}{\\textbf{-225.0\\ XP}}$",
        )
        self.assertIn("-dc2626?", rebuild_ledgers.build_net_xp_badge(-225.0))
        self.assertIn("-16a34a?", rebuild_ledgers.build_net_xp_badge(175.0))

        # Contributor with +175 historical XP and -400 penalty MUST retain exact -225.0 Net XP (NO zero floor!)
        hist_doc = {
            "deliveries": [
                {
                    "delivery_uid": "HIST-DP-1",
                    "target_repo": "web-nextjs",
                    "github": "negative_case",
                    "citizen_id": "PENDING_CITIZEN_ID",
                    "delivery_mode": "direct_push",
                    "tier": "L2",
                    "base_xp": 350.0,
                    "delivery_multiplier": 0.5,
                    "awarded_xp": 175.0,
                }
            ]
        }
        acc_doc = {
            "records": [
                {
                    "incident_id": "INC-TEST-NEG",
                    "pilot_repo": "web-nextjs",
                    "severity": "HIGH",
                    "base_xp_penalty": -400.0,
                    "occurrence_in_category": 1,
                    "repeat_escalation_multiplier": 1.0,
                    "effective_xp_penalty": -400.0,
                    "self_remediated": False,
                    "responsible_author": {"github_login": "@negative_case", "citizen_id": "PENDING_CITIZEN_ID"},
                    "preview_miss_reviewer": {"applicable": False},
                }
            ]
        }
        dual = rebuild_ledgers.compute_dual_ledger_stats({"completions": []}, hist_doc, acc_doc)
        st = dual["contrib_stats"]["unclaimed:negative_case"]
        self.assertEqual(st["total_xp"], -225.0)
        md = rebuild_ledgers.render_contributor_profile_markdown(st)
        self.assertIn("$\\color{#dc2626}{\\textbf{-225.0\\ XP}}$", md)
        self.assertIn("$\\color{#16a34a}{\\textbf{+175.0\\ XP}}$", md)
        self.assertIn("$\\color{#dc2626}{\\textbf{-400.0\\ XP}}$", md)
        self.assertIn("50% of 350 XP → +175.0 XP (Direct Push)", md)

    def test_distinct_feature_repeat_escalation_vs_same_pr_and_preview_miss_33pct(self):
        self.assertEqual(rebuild_ledgers.compute_repeat_escalation_multiplier(1), 1.0)
        self.assertEqual(rebuild_ledgers.compute_repeat_escalation_multiplier(2), 1.5)
        self.assertEqual(rebuild_ledgers.compute_repeat_escalation_multiplier(3), 2.25)
        self.assertEqual(rebuild_ledgers.compute_repeat_escalation_multiplier(4), 3.5)
        self.assertEqual(rebuild_ledgers.compute_repeat_escalation_multiplier(7), 3.5)

        # Verify 33% Preview Miss exact values across CRITICAL / HIGH / MEDIUM
        for sev, base, expected_pm in [
            ("CRITICAL", -800.0, -264.0),
            ("HIGH", -400.0, -132.0),
            ("MEDIUM", -150.0, -49.5),
        ]:
            pen = rebuild_ledgers.compute_effective_incident_penalties({
                "severity": sev,
                "base_xp_penalty": base,
                "occurrence_in_category": 1,
                "self_remediated": False,
                "preview_miss_reviewer": {
                    "applicable": True,
                    "github_login": "@reviewer_dev",
                    "shared_liability_pct": 33,
                },
            })
            self.assertEqual(pen["preview_miss_xp"], expected_pm)

        # Verify 75% Self-Remediated forgiveness reduces active penalty to 25%
        remediated = rebuild_ledgers.compute_effective_incident_penalties({
            "severity": "CRITICAL",
            "base_xp_penalty": -800.0,
            "occurrence_in_category": 1,
            "self_remediation_forgiveness_pct": 75,
            "self_remediated": True,
            "preview_miss_reviewer": {"applicable": False},
        })
        self.assertEqual(remediated["active_author_xp"], -200.0)

        # Verify real accountability-log.json preserves INC-2026-001 and applies nuanced repeat escalation on web-nextjs
        acc = json.loads((ROOT / "ledger/accountability-log.json").read_text(encoding="utf-8"))
        by_id = {r["incident_id"]: r for r in acc["records"]}
        self.assertIn("INC-2026-001", by_id)
        # INC-2026-WN-004 consolidates 2 sinks in PR #4 as single 1.0x incident + 33% Preview Miss (-132.0) on @theAwmin
        self.assertEqual(by_id["INC-2026-WN-004"]["repeat_escalation_multiplier"], 1.0)
        self.assertEqual(len(by_id["INC-2026-WN-004"]["introducing_commits"]), 2)
        self.assertEqual(by_id["INC-2026-WN-004"]["preview_miss_reviewer"]["xp_penalty"], -132.0)
        # INC-2026-WN-005 (PR #39, 6 months later, distinct education video feature) escalates to 1.5x (-600.0)
        self.assertEqual(by_id["INC-2026-WN-005"]["repeat_escalation_multiplier"], 1.5)
        self.assertEqual(by_id["INC-2026-WN-005"]["effective_xp_penalty"], -600.0)
        # INC-2026-WN-011 (PR #4, MEDIUM) records -49.5 Preview Miss on @theAwmin
        self.assertEqual(by_id["INC-2026-WN-011"]["preview_miss_reviewer"]["xp_penalty"], -49.5)

    def test_unclaimed_to_hm_id_auto_claim_migration(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            unclaimed_dir = pathlib.Path(tmpdir) / "unclaimed"
            unclaimed_dir.mkdir(parents=True)
            unclaimed_file = unclaimed_dir / "parsabr80.md"
            unclaimed_file.write_text("# unclaimed placeholder\n", encoding="utf-8")

            completions_doc = {
                "completions": [
                    {
                        "task_uid": "MR-WN-04-XSS",
                        "target_repo": "web-nextjs",
                        "science_branch": "frontend-engineering",
                        "citizen_id": "HM-2000099",
                        "github": "parsabr80",
                        "pr_url": "https://github.com/WORLD-OF-METARANG/web-nextjs/pull/250",
                        "final_score": 1200.0,
                    }
                ]
            }
            historical_doc = {
                "deliveries": [
                    {
                        "delivery_uid": "HIST-WN-PR-0044",
                        "target_repo": "web-nextjs",
                        "github": "parsabr80",
                        "citizen_id": "PENDING_CITIZEN_ID",
                        "delivery_mode": "merged_pr",
                        "pr_number": 44,
                        "tier": "L2",
                        "base_xp": 350.0,
                        "delivery_multiplier": 1.0,
                        "awarded_xp": 350.0,
                    }
                ]
            }
            accountability_doc = {
                "records": [
                    {
                        "incident_id": "INC-2026-WN-006",
                        "pilot_repo": "web-nextjs",
                        "severity": "HIGH",
                        "base_xp_penalty": -400.0,
                        "occurrence_in_category": 1,
                        "repeat_escalation_multiplier": 1.0,
                        "effective_xp_penalty": -400.0,
                        "self_remediated": False,
                        "responsible_author": {"github_login": "@parsabr80", "citizen_id": "PENDING_CITIZEN_ID"},
                        "preview_miss_reviewer": {"applicable": False},
                    }
                ]
            }

            claim_res = rebuild_ledgers.auto_claim_unclaimed_contributors(
                completions_doc,
                historical_doc,
                accountability_doc,
                profiles_dir=tmpdir,
            )
            self.assertTrue(claim_res["hist_changed"])
            self.assertTrue(claim_res["acc_changed"])
            self.assertEqual(historical_doc["deliveries"][0]["citizen_id"], "HM-2000099")
            self.assertEqual(accountability_doc["records"][0]["responsible_author"]["citizen_id"], "HM-2000099")
            self.assertFalse(unclaimed_file.exists(), "Unclaimed profile file must be removed upon auto-claim")

            dual = rebuild_ledgers.compute_dual_ledger_stats(completions_doc, historical_doc, accountability_doc)
            self.assertIn("HM-2000099", dual["contrib_stats"])
            self.assertNotIn("unclaimed:parsabr80", dual["contrib_stats"])
            # Net XP = 1200 + 350 - 400 = +1150.0
            self.assertEqual(dual["contrib_stats"]["HM-2000099"]["total_xp"], 1150.0)

    def test_forensic_bug_issue_manifest_and_dry_run_dispatcher(self):
        manifest = dispatch_forensic_bug_issues.load_manifest(ROOT / "ledger/pilot-web-nextjs-issues-manifest.json")
        self.assertTrue(manifest["governance_hold"])
        finding_ids = {i["finding_id"] for i in manifest["issues"]}
        for required_id in ("SEC-WN-01", "SEC-WN-02", "SEC-WN-03", "SEC-WN-04", "SEC-WN-05", "PERF-WN-01", "DEBT-WN-01", "ARCH-WN-01"):
            self.assertIn(required_id, finding_ids)

        dry = dispatch_forensic_bug_issues.dispatch_manifest(manifest, execute=False)
        self.assertEqual(dry["mode"], "dry_run")
        self.assertEqual(dry["count"], len(manifest["issues"]))
        self.assertTrue(all(r["status"] == "DRY_RUN_STAGED" for r in dry["results"]))

    def test_pilot_historical_bale_cards_payload_and_user_agent(self):
        payloads = send_pilot_historical_bale_cards.build_specialist_summary_payloads("web-nextjs", hub_root=ROOT)
        logins = {p["github_login"] for p in payloads}
        self.assertEqual(
            logins,
            {"hosseinqadiri", "theAwmin", "warchief98", "ehsanmarkazi", "parsabr80", "warchief99", "abbasajorlou1371", "itosoftco"},
        )
        sample = next(p for p in payloads if p["github_login"] == "warchief98")
        card = send_pilot_historical_bale_cards.render_historical_specialist_card_preview(sample)
        self.assertIn("وب‌سایت و پرتال عمومی متارنگ (Next.js)", card)
        self.assertIn("در انتظار ثبت شناسه شهروندی — پروفایل Unclaimed", card)
        self.assertIn("75% Self-Remediated", card)
        self.assertIn("contributors/profiles/warchief98.md", card)
        self.assertNotIn("contributors/profiles/unclaimed/", card)

        captured_reqs = []

        class FakeResp:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return b'{"ok":true}'

        def fake_urlopen(req, timeout=15):
            captured_reqs.append(req)
            return FakeResp()

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = send_pilot_historical_bale_cards.post_signed_historical_summary(
                sample,
                "https://router.metarang.com/api/historical-specialist-summary",
                "test-hmac-secret",
            )
        self.assertTrue(res["ok"])
        self.assertEqual(len(captured_reqs), 1)
        self.assertEqual(captured_reqs[0].get_header("User-agent"), rebuild_ledgers.METARANG_USER_AGENT)
        self.assertEqual(captured_reqs[0].get_header("X-metarang-delivery-id"), "hist_summary_sent:web-nextjs:warchief98")


if __name__ == "__main__":
    unittest.main()
