"""Wave 3C: governance investigator, claim verifier, dossier and Stage HTTP auditor tests."""
import http.server
import json
import pathlib
import sys
import tempfile
import threading
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import bot_1001_claim_verifier as cv  # noqa: E402
import bot_1001_dossier as dossier  # noqa: E402
import bot_1001_gov_investigator as inv  # noqa: E402
import run_stage_http_audit as audit  # noqa: E402

NEW_MODULES = ["bot_1001_gov_investigator", "bot_1001_claim_verifier", "bot_1001_review_responder", "bot_1001_dossier", "bot_1001_io", "run_stage_http_audit"]


def write(root: pathlib.Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


class TestModularCeiling(unittest.TestCase):
    def test_loc_ceiling(self):
        for name in NEW_MODULES:
            n = len((REPO_ROOT / "scripts" / f"{name}.py").read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(n, 140, name)


class TestInputHardening(unittest.TestCase):
    def test_slug_login_digit_validators_reject_injection(self):
        import bot_1001_io as io_mod
        for bad in ("../x", "-rf", "a/b", "a b", "", "x;rm", "."):
            with self.assertRaises(ValueError, msg=bad):
                io_mod.slug_arg(bad)
        self.assertEqual(io_mod.slug_arg("web-nextjs"), "web-nextjs")
        self.assertEqual(io_mod.login_arg("metarang-bot-1001[bot]"), "metarang-bot-1001[bot]")
        with self.assertRaises(ValueError):
            io_mod.login_arg("a;b")
        with self.assertRaises(ValueError):
            io_mod.digits_arg("1/../2")
        with self.assertRaises(ValueError):
            io_mod.fetch_comment_body("o", "r", 1, "5", "issues/../admin", "t")
        with self.assertRaises(ValueError):
            io_mod.fetch_comment_body("o", "r", 1, "5; x", "issue_comment", "t")

    def test_workflow_validates_inputs_before_use(self):
        wf = (REPO_ROOT / ".github/workflows/bot-1001-pr-responder.yml").read_text(encoding="utf-8")
        self.assertLess(wf.index("Validate dispatch inputs"), wf.index("Mint read-scoped token"))
        self.assertIn("clone --quiet --depth 1 --", wf)


class TestInvestigator(unittest.TestCase):
    def test_collision_static_vs_dynamic(self):
        cols = inv.detect_collisions(["public/robots.txt", "src/app/robots.ts", "src/app/about/page.tsx"])
        self.assertEqual([c["route"] for c in cols], ["/robots.txt"])

    def test_no_collision_when_unified(self):
        self.assertEqual(inv.detect_collisions(["src/app/robots.ts", "public/favicon.ico"]), [])


class TestClaimVerifier(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        write(self.root, "src/lib/seo/redirect-registry.ts", "const VERIFIED_LEGACY_PREFIXES = new Set(['/about.html']);\nif (VERIFIED_LEGACY_PREFIXES.has(prefix)) strip();\n")
        write(self.root, "src/lib/seo/news-resolver.ts", "if (Array.isArray(fallbackNewsData)) { use(); }\nif (upstreamFailed) { return temporary_error; }\n")
        write(self.root, "src/app/robots.ts", "export default () => ({ rules: { disallow: ['/api/', '/_next/'] } });\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_defect_then_cleared(self):
        fb = "Prefix stripping in the redirect registry creates 301s for spider-trap URLs like /about.html/news"
        res = cv.verify(fb, str(self.root), {})
        reg = [r for r in res if r["claim_id"] == "C1"]
        self.assertTrue(reg and reg[0]["verdict"] == cv.V_DEFECT and reg[0]["defect_present_in_tree"])
        write(self.root, "src/lib/seo/redirect-registry.ts", "export const rules = [];\n")
        cleared = [r for r in cv.verify(fb, str(self.root), {}) if r["claim_id"] == "C1"][0]
        self.assertFalse(cleared["defect_present_in_tree"])

    def test_news_fallback_ordering_is_detected(self):
        res = [r for r in cv.verify("news.json fallback masks upstream 500 instead of 503", str(self.root), {}) if r["claim_id"] == "C2"]
        self.assertEqual(res[0]["verdict"], cv.V_DEFECT)
        self.assertTrue(res[0]["defect_present_in_tree"])
        write(self.root, "src/lib/seo/news-resolver.ts", "if (upstreamFailed) { return temporary_error; }\nif (Array.isArray(fallbackNewsData)) { use(); }\n")
        res = [r for r in cv.verify("news.json fallback masks upstream 500 instead of 503", str(self.root), {}) if r["claim_id"] == "C2"]
        self.assertFalse(res[0]["defect_present_in_tree"])

    def test_robots_admin_probe_clears_after_unification(self):
        packet = {"topology": {"file_collisions": [{"route": "/robots.txt", "files": ["public/robots.txt", "src/app/robots.ts"]}]}}
        write(self.root, "public/robots.txt", "User-agent: *\n")
        write(self.root, "src/lib/seo/url-guard.ts", "export const x = 1;\n")
        before = [r for r in cv.verify("robots.txt X-Robots-Tag admin", str(self.root), packet) if r["claim_id"] == "C3"][0]
        self.assertTrue(before["defect_present_in_tree"])
        (self.root / "public/robots.txt").unlink()
        write(self.root, "src/lib/seo/url-guard.ts", "const ADMIN_PANEL_RE = /admin/;\n")
        after = [r for r in cv.verify("robots.txt X-Robots-Tag admin", str(self.root), {}) if r["claim_id"] == "C3"][0]
        self.assertFalse(after["defect_present_in_tree"])

    def test_gsc_cap_is_feasibility_bounded_with_persian_digits(self):
        res = cv.verify("لیست کامل ۵٬۲۲۶ URL و export جدول GSC", str(self.root), {})
        c7 = [r for r in res if r["claim_id"] == "C7"]
        self.assertEqual(c7[0]["verdict"], cv.V_BOUNDED)
        self.assertIn(str(cv.GSC_TABLE_EXPORT_ROW_CAP), json.dumps(c7[0], ensure_ascii=False))

    def test_matrix_renders_every_verdict(self):
        res = cv.verify("prefix stripping in redirect registry and GSC export of 5226 URL", str(self.root), {})
        md = cv.render_matrix_md(res)
        for r in res:
            self.assertIn(r["verdict"], md)


class TestDossier(unittest.TestCase):
    def test_stage_qa_branch_name(self):
        self.assertEqual(dossier.stage_qa_branch("MR-SEO-GSC-404-RCA-5226", "7995341433"), "fix/mr-seo-gsc-404-rca-5226-stage-qa-7995341433")

    def test_k6_evidence_requires_trusted_author_and_sha(self):
        ev = json.dumps({"staging_sha": "a" * 40, "thresholds_passed": True})
        body = f"<!-- METARANG-STAGE-K6-EVIDENCE\n{ev}\n-->"
        comment = lambda login, b: {"id": 1, "created_at": "2026-01-01", "user": {"login": login}, "body": b, "html_url": "u"}
        self.assertIsNotNone(dossier.latest_k6_evidence([comment("github-actions[bot]", body)], "a" * 40))
        self.assertIsNone(dossier.latest_k6_evidence([comment("random-user", body)], "a" * 40))
        self.assertIsNone(dossier.latest_k6_evidence([comment("github-actions[bot]", body)], "b" * 40))


class _Handler(http.server.BaseHTTPRequestHandler):
    routes = {"/loop-a": (301, "/loop-b"), "/loop-b": (301, "/loop-a"), "/chain": (301, "/hop"), "/hop": (301, "/gone"),
              "/to404": (301, "/gone"), "/ok-redirect": (301, "/fine"), "/trap": (404, None), "/gone": (404, None)}

    def do_GET(self):
        status, loc = self.routes.get(self.path, (200, None))
        self.send_response(status)
        if loc:
            self.send_header("Location", loc)
        if self.path in ("/trap", "/fine"):
            self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.end_headers()
        self.wfile.write(b"<html>ok</html>" if status == 200 else b"")

    def log_message(self, *a):
        pass


class TestStageHttpAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def viol(self, path, exp=None):
        return audit.check(audit.probe(self.base, path, 5), exp or {})

    def test_loop(self):
        self.assertIn("redirect_loop", self.viol("/loop-a"))

    def test_multi_hop_and_redirect_to_404(self):
        v = self.viol("/chain")
        self.assertTrue(any(x.startswith("multi_hop_chain") for x in v))
        self.assertIn("redirect_to_404", v)
        self.assertIn("redirect_to_404", self.viol("/to404"))

    def test_clean_single_hop_and_404_trap(self):
        self.assertEqual(self.viol("/ok-redirect", {"initial_status": [301], "final_status": [200]}), [])
        self.assertEqual(self.viol("/trap", {"final_status": [404], "x_robots_contains": "noindex"}), [])

    def test_network_error_is_reported_not_fabricated(self):
        res = audit.probe("http://nonexistent.invalid", "/", 2)
        self.assertEqual(res["error"]["type"], "dns")
        self.assertEqual(audit.check(res, {}), ["network_error:dns"])


if __name__ == "__main__":
    unittest.main()
