import unittest
from pathlib import Path

HUB_ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = HUB_ROOT / ".github" / "workflows"


class TestWave1CascadeBreaker(unittest.TestCase):
    def test_build_science_resume_breaks_bot_cascade_and_batches_staggered(self):
        wf = (WORKFLOWS / "build-science-resume.yml").read_text(encoding="utf-8")
        self.assertIn("cron: '5,35 * * * *'", wf)
        self.assertIn("!ledger/discussions-publication-queue.json", wf)
        self.assertIn("!ledger/sheets/**", wf)
        self.assertNotIn("paths-ignore:", wf, "Cannot mix paths and paths-ignore in GitHub Actions")
        self.assertIn("!contains(github.event.head_commit.message, 'chore(media-queue):')", wf)
        self.assertIn("!contains(github.event.head_commit.message, 'chore(sheets):')", wf)
        self.assertIn(
            'git commit -s -m "chore(hub): auto-sync templates, science index and verified resumes [skip ci]"',
            wf,
        )

    def test_sync_master_google_sheet_decoupled_and_clean_heredoc_pr_body(self):
        wf = (WORKFLOWS / "sync-master-google-sheet.yml").read_text(encoding="utf-8")
        self.assertNotIn("- 'ledger/sheets/**'", wf)
        self.assertIn("!contains(github.event.head_commit.message, 'chore(media-queue):')", wf)
        self.assertIn("!contains(github.event.head_commit.message, 'chore(hub):')", wf)
        self.assertIn("PR_BODY=$(cat <<'EOF'", wf)
        self.assertNotIn('\\n- **Citizen-ID:**', wf, "GH006 fallback PR body must use real newlines, not literal \\n")

    def test_sla_watchdog_staggered_off_minute_15_with_rebase_retry_and_heredoc(self):
        wf = (WORKFLOWS / "sla-watchdog.yml").read_text(encoding="utf-8")
        self.assertNotIn("cron: '15 */6 * * *'", wf, "sla-watchdog must not collide with sync-master-google-sheet at :15")
        self.assertIn("cron: '40 */6 * * *'", wf)
        self.assertIn("git pull --rebase origin main", wf)
        self.assertIn("PR_BODY=$(cat <<'EOF'", wf)
        self.assertNotIn('\\n- **Citizen-ID:**', wf, "GH006 fallback PR body must use real newlines, not literal \\n")


if __name__ == "__main__":
    unittest.main()
