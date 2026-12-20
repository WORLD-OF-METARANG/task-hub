# MR-XP-BALE-NOTIFY-01 — Full 11-Field XP Award Payload Computation, RPC-to-HMAC Fallback, Issue-Close Deduplication & Security Hardening

- **Task-UID:** `MR-XP-BALE-NOTIFY-01`
- **Parent Hub Issue:** [`WORLD-OF-METARANG/task-hub#102`](https://github.com/WORLD-OF-METARANG/task-hub/issues/102)
- **Peer Sub-Issue:** [`WORLD-OF-METARANG/github-bale-router#15`](https://github.com/WORLD-OF-METARANG/github-bale-router/issues/15)
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)

---

## English Technical Specification

### 1. Summary of Changes
1. **11-Field XP Award Payload Computation (`worker/src/xp-notify.js` & `worker/src/index.js`):**
   - Computes all 6 mandatory + 5 extra fields directly from `ledger/verified-completions.json` and `schema/repo-registry.json` on `pull_request.closed` (`merged === true`) AND verified `issues.closed` task completions (labeled `stage:completed`, `verified`, or `xp:verified`, with strict deduplication against merged PRs to prevent double-counting).
   - Emits `xp_awarded`, `base_score`, `q_exec`, `gamma_multiplier`, `activity_title`, `task_uid`, `repo_slug`, `science_branch` (Persian + English), `github_login`, `citizen_id`, cumulative `total_xp`, `branch_xp`, exact integer `delivered_tasks_count`, `developer_level` & `tier_slug` (matching `scripts/rebuild_ledgers.py` thresholds), `xp_to_next_level` & `progress_ratio`, `leaderboard_rank` & `total_contributors`, `pr_or_issue_url`, and direct `resume_url` (`https://github.com/WORLD-OF-METARANG/task-hub/blob/main/contributors/profiles/<Citizen-ID>.md`, with `#readme` fallback for guest/pending IDs).
2. **Primary RPC + Signed HMAC-SHA256 HTTP Fallback (`dispatchXpAwardNotification`):**
   - Calls `env.BALE_ROUTER.notifyXpAward(payload)` via Cloudflare Service Binding RPC first.
   - If the RPC binding is unavailable or throws, logs structured JSON diagnostics (zero silent exception swallowing) and falls back to signed HMAC-SHA256 `POST` to `env.BALE_ROUTER_XP_WEBHOOK_URL` (`X-MetaRang-Signature-256`, `X-MetaRang-Timestamp`, `X-MetaRang-Delivery-Id`).
3. **Security & Registry Hardening (`SEC-TH-01`, `SEC-TH-02`, `SEC-TH-04`):**
   - Enforced fail-closed constant-time `verifyGithubSignature()` (returns `false` when `GITHUB_WEBHOOK_SECRET` is unset) and constant-time `verifyApiKey()` / `handleAutoApproveGreenPr()`.
   - Fixed `schema/repo-registry.json` metadata for `audit-engine` (`url: https://github.com/WORLD-OF-METARANG/audit-engine`, `ci_profile: python`) and excluded `"all-40-repos"` alongside `"all-39-repos"` in multi-repo gamma calculations.
4. **Post-Build Resume Sync (`scripts/rebuild_ledgers.py` & `.github/workflows/build-science-resume.yml`):**
   - Verified `contributors/profiles/<Citizen-ID>.md` path parity with Worker `resume_url`.
   - Added `--notify-only` / `--notify-latest` optional signed HMAC-SHA256 callback in `rebuild_ledgers.py` invoked after resume commit in `build-science-resume.yml` (sharing the exact `delivery_id` so `github-bale-router` deduplicates cleanly), and added `-s` DCO sign-off to the auto-sync bot commit.

### 2. Local Verification Commands
```bash
npm --prefix worker test
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

---

<div dir="rtl" lang="fa-IR">

## مشخصات فنی فارسی

### ۱. شرح تغییرات انجام‌شده
1. **محاسبه کامل بسته ۱۱-فیلدی اعلان امتیاز XP (`worker/src/xp-notify.js` و `worker/src/index.js`):**
   - در زمان ادغام PR (`pull_request.closed` با `merged === true`) و نیز تکمیل تأییدشده ایشو (`issues.closed` دارای برچسب تأیید و بدون شمارش مضاعف با PRهای مرج‌شده)، تمامی ۶ فیلد الزامی + ۵ فیلد تکمیلی از `verified-completions.json` و `repo-registry.json` محاسبه می‌شوند (از جمله مجموع `total_xp`، امتیاز شاخه `branch_xp`، عدد صحیح `delivered_tasks_count`، رتبه سازمانی، سطح و درصد پیشرفت تا سطح بعدی، و لینک مستقیم رزومه `contributors/profiles/<Citizen-ID>.md`).
2. **ارسال دوگانه RPC و پشتیبان امضاشده HMAC-SHA256:**
   - ابتدا فراخوانی مستقیم `env.BALE_ROUTER.notifyXpAward(payload)` انجام شده و در صورت خطا یا نبود Binding، با ثبت لاگ ساختاریافته JSON (بدون بلعیدن خاموش خطا) درخواست امضاشده به `BALE_ROUTER_XP_WEBHOOK_URL` ارسال می‌شود.
3. **سخت‌سازی امنیتی و هم‌ترازی رجیستری (`SEC-TH-01`، `SEC-TH-02`، `SEC-TH-04`):**
   - تبدیل `verifyGithubSignature` به حالت قطعی Fail-Closed و مقایسه زمان‌ثابت (Constant-Time) در `verifyApiKey` و `handleAutoApproveGreenPr`.
   - اصلاح آدرس و `ci_profile` مخزن `audit-engine` در `schema/repo-registry.json` و حذف توکن `"all-40-repos"` از محاسبه ضریب `gamma`.
4. **همگام‌سازی پس از ساخت رزومه (`scripts/rebuild_ledgers.py` و `build-science-resume.yml`):**
   - افزودن کالبک اختیاری امضاشده پس از پوش رزومه به‌روزشده (با کلید یکسان `delivery_id` جهت ضدتکرار در روتر بله) و درج `-s` (امضای DCO) در کامیت خودکار ورک‌فلو.

### ۲. دستورات اعتبارسنجی محلی
```bash
npm --prefix worker test
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

</div>
