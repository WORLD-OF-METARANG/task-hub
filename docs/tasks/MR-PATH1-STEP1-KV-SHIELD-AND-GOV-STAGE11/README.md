# Task Handoff: `MR-PATH1-STEP1-KV-SHIELD-AND-GOV-STAGE11` (`task-hub`)

- **Master Hub Issue:** `WORLD-OF-METARANG/task-hub#145`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)

## English Summary
1. **Dokploy Stage Registry (`schema/repo-registry.json`):** Added `"stage_branch": "staging"` and `"dokploy_stage_enabled": true` on all 14 Dokploy Dockerized runtime repositories (`web-nextjs`, `app-reactjs`, `sso-web`, `shop-3d-web`, `faqhub-web`, `map-web`, `core-microservices`, `sso-core`, `admin-panel`, `shop-3d-api`, `faqhub-api`, `map-api`, `ai-mcp-server`, `ai-npc-engine`).
2. **Stage-First Arbitration Mirror & Taxonomy (`worker/src/arbitration-council.js`, `worker/src/taxonomy-labels.js`):**
   - Mirrored `TH-05`, `AUD-05`, `CI-05`, and `TH-04` official stage promotion protection (`staging -> main` and `promote/<TASK-UID> -> main`).
   - Registered `stage:staging-qa`, `promotion:staging-to-main`, and `hotfix:emergency-main` in `CANONICAL_LABEL_COLORS`.
3. **Staging QA Lifecycle & Caller Hardening (`worker/src/index.js`):**
   - Updated `ZERO_TOUCH_CALLER_YML` to `v2.4.0` with `concurrency` cancellation, `arbitration-gate`, and least-privilege per-job permissions (`checks: write`).
   - Updated `pull_request.closed` so merges into `stage_branch` on Dokploy runtime repos keep linked bug issues OPEN with `stage:staging-qa`, post the bilingual Dokploy Stage + `k6` QA checklist, and defer XP settlement until `main` promotion.
4. **26-Contributor Unified XP Broadcast Card Fix (`worker/src/xp-notify.js`, `worker/src/index.js`):**
   - Reads unified `ledger/contributors-xp.json` (all 26 contributors, full Net XP including historical + supervisor - penalties, with graceful fallback if absent).
   - Aligned `resolveDeveloperLevel` with the canonical 7-tier ladder up to `L7_Sovereign_Multiverse_Architect` (`>= 150,000 XP`, `🔱 Sovereign Multiverse Architect / معمار حاکم متاورس`) from `scripts/rebuild_ledgers.py`.

## فارسی — خلاصه تحویلی
1. ثبت `"stage_branch": "staging"` و `"dokploy_stage_enabled": true` برای هر ۱۴ مخزن اجرایی Dokploy در `schema/repo-registry.json`.
2. آینه‌سازی کامل `TH-05`، `AUD-05`، `CI-05` و محافظت ارتقای رسمی در `TH-04` درون `worker/src/arbitration-council.js` و افزودن برچسب‌های `stage:staging-qa`، `promotion:staging-to-main` و `hotfix:emergency-main`.
3. به‌روزرسانی `ZERO_TOUCH_CALLER_YML` با `concurrency` و `arbitration-gate` و تعویق تسویه XP هنگام ادغام در `staging` با چک‌لیست دوزبانه QA دکپلوی و `k6`.
4. رفع مغایرت کارت خبری XP با خواندن `ledger/contributors-xp.json` (۲۶ مشارکت‌کننده و Net XP کامل) و هم‌ترازی نردبان ۷ سطحی تا `L7_Sovereign_Multiverse_Architect` (`>= 150,000 XP`).

## Verification Commands
```bash
npm --prefix worker test
python3 -B -m pytest -v tests/
```
