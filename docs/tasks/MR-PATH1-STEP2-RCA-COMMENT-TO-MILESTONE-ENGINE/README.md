# Task Handoff — `MR-PATH1-STEP2-RCA-COMMENT-TO-MILESTONE-ENGINE` (`task-hub`)

- **Task-UID:** `MR-PATH1-STEP2-RCA-COMMENT-TO-MILESTONE-ENGINE`
- **Master Hub Issue:** `WORLD-OF-METARANG/task-hub#147`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)

## English — Deliverables
1. **Privacy-Safe 1405 Anniversary Citizen-ID Verification Roster (`schema/citizen-roster.schema.json`, `schema/citizen-roster.json`):**
   - Zero PII (no wallet addresses, phone numbers, emails, or financial data), enforced by `additionalProperties: false`.
   - Records claimed (`HM-2000001`, `HM-2000007`) and 10 verified pending self-claim MetaRang Citizen-IDs (including `HM-2000003` / `@alizadeh1999` as `verified-inspector`) for reporter prioritization and case-folded anti-spoof validation without touching unclaimed `contributors/profiles/*.md` files.
2. **Modular Zero-KV `scripts/rca_engine/` Package (all modules `<= 250 LOC`, dynamic `schema/repo-registry.json`):**
   - `signal_collector.py`: batched GraphQL reader (`openIssues`, `closedIssues`, `archivedIssues` with `legacy:archived`), Git cursor (`ledger/rca-triage-cursor.json`), Citizen-ID roster priority, and bot-issue shield.
   - `recurrence_detector.py`: detects bilingual human follow-up pings (`لطفا`, `برطرف`, `پیگیری`, `still broken`, `+1`), cross-repo symptom recurrences across `legacy:archived`/closed + open issues (`sso-core#49` -> `web-nextjs#224`), and `>48h` unacknowledged human bugs.
   - `cross_repo_correlator.py`: traverses `repo-topology/topology/edges.json`, `code-graph` snapshots, 21-day commits, and read-only Code Scanning alerts (explicitly classifying `core-microservices` `#107..#110`) to emit upstream-before-downstream `LOCKSTEP` + `GOV-STAGE-11` RCA blueprints.
   - `milestone_scheduler.py` + `templates.py` + `github_client.py`: idempotently creates/reuses GitHub Milestones with SLA `due_on` (`P0: 24h`, `P1: 72h`, `P2: 7d`), Master `[MR-RCA-<REPO>-<ISSUE>]` Issues in `task-hub`, native Sub-Issues on implicated upstream/downstream repos, Git ledger state (`ledger/rca-triage-ledger.json`, `0` KV writes), and one polite bilingual acknowledgement comment (`<!-- METARANG-RCA-ID:<sha256> -->`).
3. **Scheduled Zero-KV Workflow & Unit Tests:**
   - Added 40-char SHA-pinned `.github/workflows/rca-comment-to-milestone.yml` (`*/30 * * * *` cron + `workflow_dispatch` with `dry_run`, `max_escalations`, `target_issue`, `MAX_ESCALATIONS_PER_RUN: 3`).
   - Added full regression suite `tests/test_rca_comment_to_milestone_engine.py`.

## فارسی — خلاصه تحویل
1. ایجاد فهرست ایمن و بدون PII احراز هویت شهروندان (`schema/citizen-roster.json` و `schema/citizen-roster.schema.json`) بدون تغییر نام فایل‌های پروفایل Claimنشده.
2. پیاده‌سازی موتور ماژولار `scripts/rca_engine/` (هر ماژول `<= 250 LOC`، صفر نوشتن Cloudflare KV، خواندن پویا از `schema/repo-registry.json`) برای کشف پیگیری‌های انسانی، تکرار میان‌مخزنی (`sso-core#49` ← `web-nextjs#224`)، تحلیل توپولوژی و هشدارهای Code Scanning، ساخت مایلستون SLA و زیر-ایشوهای بومی و ارسال یک دیدگاه دوزبانه با `<!-- METARANG-RCA-ID:<sha256> -->`.
3. افزودن ورک‌فلو SHA-پین‌شده `.github/workflows/rca-comment-to-milestone.yml` و آزمون‌های کامل `tests/test_rca_comment_to_milestone_engine.py`.

## Verification Commands
```bash
python3 -B -m unittest discover -s tests -v
npm --prefix worker test
```
