import json
import re
import sys
import unittest
from pathlib import Path

HUB_ROOT = Path(__file__).resolve().parents[1]
if str(HUB_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HUB_ROOT / "scripts"))

import compile_sheets_manifest as csm  # noqa: E402
import push_master_sheet_gcp as pmsg  # noqa: E402
from sheets_compiler.gcp_auth import build_public_tab_url, extract_spreadsheet_id  # noqa: E402
from sheets_compiler.matrix_merger import compute_tab_matrix  # noqa: E402


class TestPath1Step3SheetsAndAbout(unittest.TestCase):
    def test_repo_registry_bilingual_about_metadata_and_schema(self):
        schema = json.loads((HUB_ROOT / "schema" / "repo-registry.schema.json").read_text(encoding="utf-8"))
        reg = json.loads((HUB_ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
        self.assertEqual(reg["organization"], "WORLD-OF-METARANG")
        self.assertEqual(reg["total_repositories"], len(reg["repositories"]))
        for k in schema["required"]:
            self.assertIn(k, reg)

        topic_re = re.compile(r"^[a-z0-9][a-z0-9-]{0,49}$")
        legacy_re = re.compile(r"\b(iranpsc|behesht|35\s+repos|39\s+repos|40\s+repos|41\s+repos)\b", re.IGNORECASE)
        for repo in reg["repositories"]:
            about = repo.get("about_description", "")
            self.assertIn(" | ", about, f"Missing bilingual separator on {repo['name']}")
            self.assertLessEqual(len(about), 230, f"about_description > 230 chars on {repo['name']}")
            self.assertIsNone(legacy_re.search(about), f"Legacy wording on {repo['name']}: {about}")
            self.assertTrue(str(repo.get("homepage_url", "")).startswith("https://"))
            topics = repo.get("topics") or []
            self.assertGreaterEqual(len(topics), 5)
            self.assertLessEqual(len(topics), 10)
            self.assertIn("metarang", topics)
            self.assertEqual(len(set(topics)), len(topics))
            for t in topics:
                self.assertRegex(t, topic_re)

    def test_10tab_contract_compiled_manifest_and_all_gs_under_140_loc(self):
        contract = json.loads((HUB_ROOT / "schema" / "master-sheet-contract.json").read_text(encoding="utf-8"))
        self.assertEqual(len(contract["tabs"]), 17)
        has_local_siblings = (
            (HUB_ROOT.parent / "core-algorithms" / "catalog" / "algorithms-registry.json").is_file()
            and (HUB_ROOT.parent / "audit-engine" / "catalog" / "dossier-url-index.json").is_file()
        )
        manifest = csm.compile_sheets_manifest(HUB_ROOT.parent, allow_network=not has_local_siblings, check_only=True)
        committed = json.loads((HUB_ROOT / "ledger" / "sheets" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["manifest_sha256"], committed["manifest_sha256"])
        self.assertEqual(committed["tab_count"], 17)

        by_name = {t["sheet_name"]: t for t in committed["tabs"]}
        self.assertEqual(by_name["Remediation_Waves"]["col_count"], 18)
        self.assertEqual(by_name["Inquiry_Prompt_Bench"]["col_count"], 8)
        self.assertEqual(by_name["DAO_Prompt_Votes"]["col_count"], 13)
        self.assertEqual(by_name["Discussions_Queue"]["col_count"], 22)
        self.assertEqual(by_name["Repo_Registry"]["col_count"], 11)
        self.assertEqual(by_name["Issues_Queue"]["col_count"], 35)
        self.assertEqual(by_name["Repo_Readmes_Master"]["col_count"], 14)
        self.assertEqual(by_name["Org_Audit_Snapshots"]["col_count"], 12)
        self.assertEqual(by_name["Contributors_Master"]["col_count"], 19)
        self.assertEqual(by_name["Forensic_Bugs_Tracker"]["col_count"], 14)
        self.assertGreaterEqual(by_name["Forensic_Bugs_Tracker"]["row_count"], 205)
        self.assertEqual(by_name["Historical_Tasks_Catalog"]["col_count"], 13)
        self.assertGreaterEqual(by_name["Historical_Tasks_Catalog"]["row_count"], 1676)
        self.assertEqual(by_name["Core_Algorithms_Registry"]["col_count"], 18)
        self.assertGreaterEqual(by_name["Core_Algorithms_Registry"]["row_count"], 88)
        self.assertEqual(by_name["Template_Schema"]["col_count"], 12)
        self.assertGreaterEqual(by_name["Template_Schema"]["row_count"], 64)
        self.assertEqual(by_name["Master_Task_Backlog"]["col_count"], 29)
        self.assertGreaterEqual(by_name["Master_Task_Backlog"]["row_count"], 200)
        self.assertEqual(by_name["Automations_Registry"]["col_count"], 14)
        self.assertEqual(by_name["Automations_Registry"]["row_count"], 91)

        self.assertFalse((HUB_ROOT / "scripts" / "google-sheets-oneway-discussions-sync.gs").exists())
        gs_files = sorted((HUB_ROOT / "scripts" / "sheets-modules").glob("*.gs"))
        self.assertEqual(len(gs_files), 9)
        for fp in gs_files:
            loc = len(fp.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(loc, 135, f"{fp.name} exceeds 135 LOC ({loc})")

        for py_fp in [
            HUB_ROOT / "scripts" / "compile_sheets_manifest.py",
            HUB_ROOT / "scripts" / "push_master_sheet_gcp.py",
            HUB_ROOT / "scripts" / "sheets_compiler" / "core_tabs.py",
            HUB_ROOT / "scripts" / "sheets_compiler" / "extended_tabs.py",
            HUB_ROOT / "scripts" / "sheets_compiler" / "gcp_auth.py",
            HUB_ROOT / "scripts" / "sheets_compiler" / "matrix_merger.py",
        ]:
            loc = len(py_fp.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(loc, 300, f"{py_fp.name} exceeds 300 LOC ({loc})")

    def test_gcp_sync_helpers_dry_run_and_matrix_preservation(self):
        sid = extract_spreadsheet_id("https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz/edit?usp=sharing")
        self.assertEqual(sid, "1AbCdEfGhIjKlMnOpQrStUvWxYz")
        tab_url = build_public_tab_url("https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz/edit?usp=sharing", 4242)
        self.assertIn("gid=4242", tab_url)

        dry = pmsg.run_live_gcp_sync(dry_run=True)
        self.assertTrue(dry["ok"])
        self.assertEqual(dry["tab_count"], 17)

        # Verify P2:U preservation and formula preservation in compute_tab_matrix
        spec = {
            "strategy": "MIRROR_PRESERVE_COLS",
            "key_column": "id",
            "preserve_cols": [2],
            "headers": ["id", "val", "social"],
        }
        res = compute_tab_matrix(
            spec,
            {"headers": ["id", "val", "social"], "rows": [["k1", "new", "DEFAULT"]]},
            [["id", "val", "social"], ["k1", "=1+1", "https://linkedin.com/custom"]],
            [],
        )
        self.assertEqual(res[1][1], "=1+1")
        self.assertEqual(res[1][2], "https://linkedin.com/custom")

    def test_gcp_sync_protection_unprotected_ranges_validation_and_code_gs_stub(self):
        code_gs = HUB_ROOT / "apps-script" / "Code.gs"
        self.assertTrue(code_gs.is_file())
        self.assertLessEqual(len(code_gs.read_text(encoding="utf-8").splitlines()), 30)
        self.assertEqual(pmsg._col_letter(1), "A")
        self.assertEqual(pmsg._col_letter(22), "V")
        self.assertEqual(pmsg._col_letter(27), "AA")

        contract = json.loads((HUB_ROOT / "schema" / "master-sheet-contract.json").read_text(encoding="utf-8"))
        disc_spec = next(t for t in contract["tabs"] if t["sheet_name"] == "Discussions_Queue")
        prot = pmsg.build_protection_request(disc_spec, 1003, ["owner@example.com", "sa@example.iam.gserviceaccount.com"])
        unprot = prot["addProtectedRange"]["protectedRange"].get("unprotectedRanges")
        self.assertEqual(len(unprot), 1)
        self.assertEqual(unprot[0]["startRowIndex"], 2)
        self.assertEqual(unprot[0]["startColumnIndex"], 15)
        self.assertEqual(unprot[0]["endColumnIndex"], 21)

        issues_spec = next(t for t in contract["tabs"] if t["sheet_name"] == "Issues_Queue")
        slugs = pmsg.load_active_repo_slugs(contract)
        self.assertGreaterEqual(len(slugs), 41)
        val_reqs = pmsg.build_validation_expansion_requests(issues_spec, 1002, issues_spec["headers"], 50, slugs)
        self.assertEqual(len(val_reqs), 2)
        cond = val_reqs[-1]["setDataValidation"]["rule"]["condition"]
        self.assertEqual(cond["type"], "ONE_OF_LIST")
        self.assertEqual(len(cond["values"]), len(slugs))

        import tempfile
        live_sheets = {t["sheet_name"]: {"properties": {"sheetId": idx}} for idx, t in enumerate(contract["tabs"], 1)}
        with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8") as tf:
            json.dump({"manifest_sha256": "sha_12tab_ok", "tab_count": len(contract["tabs"])}, tf)
            tf.flush()
            links_path = Path(tf.name)
            self.assertTrue(pmsg._should_skip_unchanged("sha_12tab_ok", live_sheets, contract, links_path, force=False))
            self.assertFalse(pmsg._should_skip_unchanged("sha_12tab_ok", live_sheets, contract, links_path, force=True))
            self.assertFalse(pmsg._should_skip_unchanged("different_sha", live_sheets, contract, links_path, force=False))


if __name__ == "__main__":
    unittest.main()
