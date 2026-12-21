# MR-STAGE1-CROSSREPO-ARBITER-TH04-AND-DOSSIER-LINKS — Conflict-Free Governance Stage 1

- **Master Hub Issue:** https://github.com/WORLD-OF-METARANG/task-hub/issues/139
- **Attached Sub-Issues:** `audit-engine#18`, `ci-actions#30`, `github-bale-router#34`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)

## فارسی — خلاصه تحویل مرحله ۱
۱. **اصلاح لینک‌های `FORENSIC_DOSSIER.md` و کد منبع (`file:line#L`):**
   - `scripts/dispatch_forensic_bug_issues.py` ارتقا یافت تا تمامی ارجاعات پرونده جرم‌شناسی با لینک کلیک‌پذیر کامل `https://github.com/WORLD-OF-METARANG/audit-engine/blob/main/catalog/<category>/<repo>/FORENSIC_DOSSIER.md` و لنگرهای `file:line` با لینک مستقیم `#Lstart-Lend` تولید شوند.
   - اسکریپت تکرارپذیر `scripts/repair_dispatched_issue_links.py` (با مکث ایمن ۱.۵ ثانیه) برای به‌روزرسانی تمام ایشوهای باز سازمان اضافه شد.
۲. **رفع بن‌بست متقارن `TH-04` و اتصال خودکار Dependabot (`TH-01`):**
   - `worker/src/arbitration-council.js` به صف اولویت‌دار تک‌اجاره‌دار (`LEASE_HOLDER` در برابر `TH-04-QUEUED`)، بستن خودکار PRهای تکراری/منسوخ (`PR #24` pattern)، اتصال خودکار PRهای `dependabot[bot]` به شناسه نگهداری `MR-MAINT-DEPS-<REPO>` و بازکردن خودکار صف همراه با `update-branch` / `@dependabot rebase` در `pull_request.closed` (`worker/src/index.js`) مجهز شد.
۳. **موتور داوران عدم تداخل مخازن مصرف‌کننده (`arbiter:consumer:<repo>`) و ادغام موازی هماهنگ (`LOCKSTEP_READY`):**
   - ماژول `worker/src/cross-repo-consumer-arbiter.js` تغییرات ناسازگار API/DTO/Auth/CORS/Proto/ABI/SDK را تشخیص داده، رأی `VETO` (`CONS-01`) صادر می‌کند، ایشوی همگام‌سازی `[MR-SYNC-<UPSTREAM>-TO-<CONSUMER>-PR<N>]` با شناسه مشترک `Lockstep-Group-UID` را به صورت تکرارپذیر ایجاد و متصل می‌کند و پس از سبز شدن PR همراه، وضعیت `LOCKSTEP_READY` را فعال می‌سازد.
   - قانون الحاق زمانی چندرباته بدون هیچ‌گونه ویرایش `PATCH` روی کامنت‌های قبلی به صورت کامل حفظ شده است.

## English — Stage 1 Deliverable Summary
1. **Clickable 41-Repo Dossier & Source Permalinks:** Upgraded `scripts/dispatch_forensic_bug_issues.py` and added idempotent `scripts/repair_dispatched_issue_links.py` (1.5s pacing) to guarantee verified clickable `https://github.com/WORLD-OF-METARANG/audit-engine/blob/main/catalog/.../FORENSIC_DOSSIER.md` URLs and `#L<start>-L<end>` code anchors.
2. **TH-04 Priority-Lease, Auto-Supersede, Auto-Unblock & Dependabot Binding:** Upgraded `worker/src/arbitration-council.js` and `worker/src/index.js` so the #1 ranked overlapping PR receives `TH-04: PASS [Active Merge Lease Holder]`, lower-ranked followers queue as `TH-04-QUEUED`, stale duplicate/workflow PRs auto-supersede, `pull_request.closed` auto-updates/rebases & re-arbitrates followers, and Dependabot PRs auto-bind to `MR-MAINT-DEPS-<REPO>`.
3. **Cross-Repo Consumer-Impact Arbiters (`arbiter:consumer:<repo>`) & Lockstep Gate:** Added `worker/src/cross-repo-consumer-arbiter.js` detecting breaking contract changes, casting consumer `VETO` (`CONS-01`), idempotently auto-registering `[MR-SYNC-...]` issues with `Lockstep-Group-UID`, and unlocking `LOCKSTEP_READY` parallel merge once companion PRs pass CI + `cross-repo-contract-health`.
4. **Chronological Append-Only Invariant:** Preserves multi-bot chronological timeline with `0` `PATCH` edits on PR comments/reviews.

## Verification Commands
```bash
cd worker && npm test
pytest -v tests/test_stage1_dossier_links_and_backfill.py
```
