import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class TestMrArbitrationGateAndMediaFix01(unittest.TestCase):
    def test_build_science_resume_concurrency_and_retry_loop(self):
        wf_path = ROOT / ".github" / "workflows" / "build-science-resume.yml"
        text = wf_path.read_text(encoding="utf-8")
        self.assertIn("group: task-hub-build-science-resume", text)
        self.assertIn("cancel-in-progress: false", text)
        self.assertIn("for attempt in 1 2 3; do", text)
        self.assertIn("git fetch origin main", text)
        self.assertIn("git rebase origin/main", text)
        self.assertIn("git rebase --abort", text)
        self.assertIn('if [ "$PUSHED" -ne 1 ]; then', text)

    def test_dao_had_e_tasar_arbitration_roadmap_completeness(self):
        doc_path = ROOT / "docs" / "governance" / "DAO_HAD_E_TASAR_ARBITRATION_ROADMAP.md"
        self.assertTrue(doc_path.is_file(), "Missing DAO_HAD_E_TASAR_ARBITRATION_ROADMAP.md")
        text = doc_path.read_text(encoding="utf-8")
        for required_marker in (
            "Phase A",
            "Phase B",
            "Phase C",
            "governance-arbitration-quorum",
            "arbiter:task-hub",
            "arbiter:ci-actions",
            "arbiter:repo-topology-code-graph",
            "arbiter:audit-engine",
            "arbiter:executive-specs-docs",
            "HadETasarEngine.sol",
            "Preview Miss (33%)",
            "Q1",
            "Q8",
            "حد تأثیر",
        ):
            self.assertIn(required_marker, text, f"Missing required roadmap section/marker: {required_marker}")


if __name__ == "__main__":
    unittest.main()
