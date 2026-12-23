import json
import pathlib
import re
import sys
import unittest
import urllib.request

HUB_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HUB_ROOT / "scripts"))

import metarang_preflight as pf  # noqa: E402

RULE_CODE_LITERAL_RE = re.compile(
    r"""["']((?:TH|CI|TOPO|AUD|DOC|CONS|PRIV|DATA)-(?:[0-9]{2}(?:-[A-Z]+)?|PASS|LEASE|QUEUED)|CG-ALGO-01|LOCKSTEP_READY|AE-(?:MOD-01|HC-02|ISO-03|SIM-04))["']"""
)


def _load_constitution() -> dict:
    local_sibling = HUB_ROOT.parent / "executive-specs" / "constitution" / "governance-constitution.json"
    if local_sibling.is_file():
        return json.loads(local_sibling.read_text(encoding="utf-8"))
    url = "https://raw.githubusercontent.com/WORLD-OF-METARANG/executive-specs/main/constitution/governance-constitution.json"
    req = urllib.request.Request(url, headers={"User-Agent": "WORLD-OF-METARANG-Hub-Parity-Check"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


class TestConstitutionArbiterParityAndPreflight(unittest.TestCase):
    def test_worker_arbiter_rule_codes_match_living_constitution_100_percent(self):
        constitution = _load_constitution()
        registered = {r["rule_code"] for r in constitution.get("arbiter_rule_registry", [])}
        self.assertGreaterEqual(len(registered), 48)

        worker_sources = [
            HUB_ROOT / "worker" / "src" / "arbitration-council.js",
            HUB_ROOT / "worker" / "src" / "privilege-escalation-guard.js",
            HUB_ROOT / "worker" / "src" / "data-sovereignty-guard.js",
            HUB_ROOT / "worker" / "src" / "cross-repo-consumer-arbiter.js",
            HUB_ROOT / "worker" / "src" / "algorithm-drift-monitor.js",
        ]
        enforced: set[str] = set()
        for fp in worker_sources:
            self.assertTrue(fp.is_file(), f"Missing {fp}")
            enforced.update(RULE_CODE_LITERAL_RE.findall(fp.read_text(encoding="utf-8")))

        self.assertIn("CG-ALGO-01", enforced)
        self.assertIn("TH-04-QUEUED", enforced)
        self.assertIn("CONS-01", enforced)
        for ae_code in ("AE-MOD-01", "AE-HC-02", "AE-ISO-03", "AE-SIM-04"):
            self.assertIn(ae_code, enforced)
        for priv_code in ("PRIV-01", "PRIV-02", "PRIV-03", "PRIV-04"):
            self.assertIn(priv_code, enforced)
        for data_code in ("DATA-01", "DATA-02", "DATA-03"):
            self.assertIn(data_code, enforced)
        missing = enforced - registered
        self.assertEqual(missing, set(), f"Unregistered Worker arbiter rule code(s): {sorted(missing)}")

    def test_preflight_brief_dynamic_repo_count_and_markdown_render(self):
        reg = json.loads((HUB_ROOT / "schema" / "repo-registry.json").read_text(encoding="utf-8"))
        expected_n = len(reg.get("repositories", []))

        brief = pf.build_preflight_brief(
            ["core-microservices", "web-nextjs"],
            org_root=HUB_ROOT.parent,
            live_leases=False,
            allow_network=True,
        )
        self.assertEqual(brief["active_repository_count"], expected_n)
        self.assertGreaterEqual(len(brief["active_laws"]), 14)
        self.assertEqual(len(brief["repositories"]), 2)
        self.assertIn("CG-ALGO-01", brief["registered_arbiter_rule_codes"])
        self.assertIn("TH-05", brief["registered_arbiter_rule_codes"])
        self.assertIn("AUD-05", brief["registered_arbiter_rule_codes"])
        self.assertIn("CI-05", brief["registered_arbiter_rule_codes"])
        self.assertIn("AE-MOD-01", brief["registered_arbiter_rule_codes"])
        self.assertIn("PRIV-01", brief["registered_arbiter_rule_codes"])
        self.assertIn("PRIV-04", brief["registered_arbiter_rule_codes"])
        self.assertIn("DATA-01", brief["registered_arbiter_rule_codes"])
        self.assertIn("DATA-04", brief["registered_arbiter_rule_codes"])
        self.assertEqual(len(brief.get("ratified_domain_parameters", [])), 12)

        md = pf.render_markdown_brief(brief)
        self.assertIn("WORLD-OF-METARANG/core-microservices", md)
        self.assertIn("WORLD-OF-METARANG/web-nextjs", md)
        self.assertIn("GOV-ALGO-10", md)
        self.assertIn("GOV-STAGE-11", md)
        self.assertIn("GOV-PRIV-13", md)
        self.assertIn("GOV-DATA-14", md)
        self.assertIn("B2-01", md)

    def test_bootloaders_present_and_no_hardcoded_repo_count_in_preflight(self):
        pf_text = (HUB_ROOT / "scripts" / "metarang_preflight.py").read_text(encoding="utf-8")
        self.assertIn("repo-registry.json", pf_text)
        self.assertIsNone(re.search(r"\b(35|39|40|41)\s+repositor", pf_text, re.IGNORECASE))
        for fp in (HUB_ROOT / "GEMINI.md", HUB_ROOT / "AGENTS.md"):
            txt = fp.read_text(encoding="utf-8")
            self.assertIn("Autonomous Preflight Bootloader", txt)
            self.assertIn("metarang_preflight.py", txt)


if __name__ == "__main__":
    unittest.main()
