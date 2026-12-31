"""Tier-0 Governance Control-Plane Registry, GOV-WAVE Top Ordering, AE-HC-02 & Dual DAO Tally Tests (<= 115 LOC)."""
from __future__ import annotations

import json, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import dao_prompt_discussions as dpd  # noqa: E402


class TestGovernanceFirstWavesAndAutomations(unittest.TestCase):
    def test_ae_hc02_zero_static_slug_arrays_and_strict_loc_caps(self):
        reg = json.loads((HUB_ROOT / "schema/repo-registry.json").read_text(encoding="utf-8"))
        known_slugs = {str(r["name"]).strip().lower() for r in (reg.get("repositories") or []) if r.get("name")}
        gov_plane = json.loads((HUB_ROOT / "schema/governance-control-plane.json").read_text(encoding="utf-8"))
        gov_entries = gov_plane.get("repositories") or []
        self.assertEqual(len(gov_entries), 13)
        self.assertTrue({r["slug"] for r in gov_entries}.issubset(known_slugs))

        loc_caps = [
            ("schema/governance-control-plane.json", 55),
            ("scripts/compile_sheets_manifest.py", 130),
            ("scripts/dao_prompt_discussions.py", 131),
            ("scripts/sheets_compiler/governance_plane_auditor.py", 124),
            ("scripts/sheets_compiler/wave_signal_reconciler.py", 130),
            ("scripts/sheets_compiler/remediation_waves_tab.py", 130),
            ("scripts/sheets_compiler/remediation_waves_sync.py", 130),
            ("scripts/sheets_compiler/dao_prompt_votes_tab.py", 130),
            ("scripts/sheets_compiler/operational_tabs.py", 130),
            ("tests/test_remediation_waves_and_inquiry.py", 130),
            ("tests/test_governance_first_waves_and_automations.py", 115),
            ("docs/tasks/MR-GOV-CONTROL-PLANE-FIRST-AUDIT-01/README.md", 45),
        ]
        for rel, cap in loc_caps:
            fp = HUB_ROOT / rel
            raw = fp.read_bytes()
            self.assertNotIn(b"\r", raw, f"CRLF forbidden in {rel}")
            txt = raw.decode("utf-8")
            self.assertLessEqual(len(txt.splitlines()), cap, f"{rel} exceeds {cap} LOC")
            if rel.startswith("scripts/"):
                self.assertNotIn("urllib.request." + "urlopen", txt)
                hits = {m.group(1) for m in re.finditer(r"""["']([a-z0-9.-]+)["']""", txt) if m.group(1) in known_slugs}
                self.assertLess(len(hits), 5, f"AE-HC-02 static 5+ slug set in {rel}: {sorted(hits)}")

    def test_gov_waves_strictly_above_product_waves_partition_parity_and_wave01_sha(self):
        gov_slugs = {r["slug"] for r in json.loads((HUB_ROOT / "schema/governance-control-plane.json").read_text(encoding="utf-8"))["repositories"]}
        sig = json.loads((HUB_ROOT / "ledger/live_governance_signals.json").read_text(encoding="utf-8"))
        rw = [r for r in json.loads((HUB_ROOT / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8"))["rows"] if not str(r[0]).startswith("📊")]
        ipb = json.loads((HUB_ROOT / "ledger/sheets/inquiry_prompt_bench.json").read_text(encoding="utf-8"))["rows"]
        areg = json.loads((HUB_ROOT / "ledger/automations-registry.json").read_text(encoding="utf-8"))
        self.assertEqual(areg["row_count"], 90)
        self.assertIn("governance_plane_audit", sig)

        gov_idxs = [i for i, r in enumerate(rw) if str(r[0]).startswith("GOV-WAVE-")]
        prod_idxs = [i for i, r in enumerate(rw) if str(r[0]).startswith("WAVE-")]
        self.assertTrue(gov_idxs and prod_idxs and max(gov_idxs) < min(prod_idxs))
        for i in gov_idxs:
            self.assertIn(rw[i][4], gov_slugs)
        for i in prod_idxs:
            self.assertNotIn(rw[i][4], gov_slugs)
            self.assertIn("[QUEUED_BEHIND_GOV_WAVES]", str(rw[i][9]))

        open_gov_repos = {f["repo"] for f in sig["open_findings"] if f["repo"] in gov_slugs}
        self.assertEqual({rw[i][4] for i in gov_idxs if rw[i][14] != "MERGED"}, open_gov_repos)
        self.assertEqual(sum(len([x for x in str(r[5]).split(",") if x.strip()]) for r in rw), sig["total_open_signals_scored"])
        self.assertTrue(str(rw[0][0]).startswith("GOV-WAVE-"))
        self.assertTrue(str(ipb[0][1]).startswith("=IFERROR(") and str(rw[0][0]) in str(ipb[0][1]))

        qids = [str(q["question_id"]) for q in json.loads((HUB_ROOT / "ledger/inquiry_questions_bank.json").read_text(encoding="utf-8"))["questions"]]
        w1_sha, _ = dpd.compute_canonical_prompt_sha256("WAVE-01", rw, qids)
        self.assertEqual(w1_sha, "ec73b09704d5206d47bd3102bbe6b9bd36c64cc00c30f283bb79dc5e9f667f08")

    def test_dual_discussion_tally_and_isolated_tmp_16tab_determinism(self):
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "isolated" / "task-hub"
            for sub in ("schema", "scripts", "ledger"):
                shutil.copytree(HUB_ROOT / sub, iso / sub)
            chk = subprocess.run([sys.executable, "-B", "scripts/compile_sheets_manifest.py", "--check", "--offline"], cwd=iso, capture_output=True, text=True, check=False)
            self.assertEqual(chk.returncode, 0, chk.stderr)
            self.assertIn("17 tabs verified", chk.stdout)

            disc13 = {"id": "D_13", "number": 13, "title": "[DAO-PROMPT-VOTE] PROMPT-WAVE-01 — Wave 01", "url": "https://github.com/WORLD-OF-METARANG/dao-governance/discussions/13", "createdAt": "2026-12-27T08:00:04Z", "body": "PROMPT_SHA256: `ec73b09704d5206d47bd3102bbe6b9bd36c64cc00c30f283bb79dc5e9f667f08`", "author": {"login": "world-of-metarang-governance-app"}, "reactions": {"nodes": [{"content": "THUMBS_UP", "createdAt": "2026-12-27T09:00:00Z", "user": {"login": "hosseinqadiri"}}]}, "comments": {"nodes": []}}
            def fake_gql(query, variables):
                if "createDiscussion" in query:
                    return 200, {"data": {"createDiscussion": {"discussion": {"id": "D_14", "number": 14, "title": variables["title"], "url": "https://github.com/WORLD-OF-METARANG/dao-governance/discussions/14", "createdAt": "2026-12-27T13:30:00Z", "body": variables["body"], "author": {"login": "world-of-metarang-governance-app"}, "reactions": {"nodes": []}, "comments": {"nodes": []}}}}}
                return 200, {"data": {"repository": {"discussions": {"nodes": [disc13]}}}}
            res = dpd.publish_and_tally_dao_prompts(iso, gql_fn=fake_gql)
            self.assertIn(res["prompts"]["WAVE-01"]["verdict"], ("APPROVED_FAST_TRACK", "FINAL_DAO_APPROVED"))
            self.assertEqual(res["prompts"]["WAVE-01"]["developer_plus_net_units"], 76)
            top_w = [r for r in json.loads((iso / "ledger/sheets/remediation_waves.json").read_text(encoding="utf-8"))["rows"] if not str(r[0]).startswith("📊")][0][0]
            self.assertEqual(res["prompts"][top_w]["discussion_number"], 14)


if __name__ == "__main__":
    unittest.main()
