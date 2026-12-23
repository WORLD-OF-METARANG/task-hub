# Task Handoff — `MR-AUTON-W2-GOV-DATA-14-AND-SECURITY-HARDENING`

- **Repository:** `WORLD-OF-METARANG/task-hub`
- **Master Hub Issue:** `WORLD-OF-METARANG/task-hub#183`
- **Citizen-ID:** `HM-2000001`

## English Summary
1. Adds modular `worker/src/data-sovereignty-guard.js` (`<= 140 LOC`) wired into `worker/src/arbitration-council.js` with 17-case fixture parity against `ci-actions/scripts/data_sovereignty_gate.py`.
2. Embeds `<!-- METARANG-DATA-IMPACT-MANIFEST -->` in arbitration comments and includes `data_impact_digest` inside `ARB-DIGEST` deduplication.
3. Enforces `DATA-03` `HOLD: ARCHITECT_DATA_ARBITRATION_REQUIRED` (`action_required` check-run, `arbitration:architect-data-review` label, deduplicated Bale alert mentioning `[مدیریت گیت](uid:1296860573)`), and wires `pull_request_review.submitted` so personal `hosseinqadiri` `APPROVED` review with `[ARCHITECT-DATA-APPROVED: HM-2000001]` on `head_sha` transitions checks to green immediately.
4. Verifies `hotfix:emergency-main` / `override:architect` labeler identity (`hosseinqadiri` only) via GitHub Issue Events API, hardens `worker/src/staged-publication-queue.js` with `worker/src/publication-prompt-sanitizer.js` (`x-goog-api-key`, `system_instruction`, `<untrusted_source>`, secret/link sanitization), and refreshes governance graph headers to Constitution `v2.5.0`.

## خلاصه فارسی
همترازی کامل ورکر `task-hub` با قانون اساسی **`GOV-DATA-14`** (`DATA-01..04`)، قفل شخصی معمار (`hosseinqadiri`) با برچسب `arbitration:architect-data-review` و هشدار بله با منشن `[مدیریت گیت](uid:1296860573)`، بازگشایی آنی روی رویداد `pull_request_review.submitted`، احراز هویت برچسب‌گذار، و ایزوله‌سازی پرامپت در `staged-publication-queue.js`.
