# Decentralized 13-Tab DAO Prompt Voting & Stage-11 Merge Engine (`MR-GOV-DAO-PROMPT-VOTING-01`)

- **Task-UID:** `MR-GOV-DAO-PROMPT-VOTING-01` · **Epic:** `EP-ORG-AUDIT-00`
- **Repository:** `WORLD-OF-METARANG/task-hub` · **Operator:** `@hosseinqadiri` (`Citizen-ID: HM-2000001`)
- **Governance Laws:** `GOV-BUGFIRST-16` · `GOV-STAGE-11` · `AUD-05` · `AE-MOD-01` · `AE-SIM-04` · `GOV-PRIV-13`

## English Architecture Summary
1. **Control-Plane & Cloud Logging Hardening:** Stages all root telemetry/DAO ledgers in `.github/workflows/build-science-resume.yml` (`STAGE_PATHS`) and parses `gcp_project_id` + `X-Goog-User-Project` in `scripts/sheets_compiler/apps_script_client.py`.
2. **13-Tier `Had-e-Tasar` Citizen Crawler & 24h DAO Prompt Engine:** `scripts/sheets_compiler/citizen_impact_crawler.py` verifies citizen score/level against `api.metarang.com/api/citizen/{code}` (clamping MySQL primary keys `> 13`, auto-binding `ledger/contributors-xp.json`, rejecting spoofed Citizen-IDs, and enforcing progressive burn). `scripts/dao_prompt_discussions.py` publishes bot-authored `[DAO-PROMPT-VOTE] PROMPT-WAVE-01` Discussions to `WORLD-OF-METARANG/dao-governance` (`R_kgDOVN18Ng` / `DIC_kwDOVN18Ns4DI3-Q`) and tallies 24h votes.
3. **13-Tab Master Sheet Contract & `Q-01..Q-12` Workbench:** Upgrades `schema/master-sheet-contract.json` (`v1.3.0`) to 13 tabs (`DAO_Prompt_Votes` via `MIRROR_PRESERVE_COLS` + `Inquiry_Prompt_Bench` `Q-01..Q-12` with `B1:B1,G4:H15` unlocked and 24h DAO tally card).
4. **Live Uncached DAO Verdict & `GOV-STAGE-11` Merge Gates:** `worker/src/dao-prompt-voting.js`, `sheets-merge-gates.js`, `sheets-merge-dispatcher.js`, and `07_WaveMergeDispatcher.gs` enforce uncached fail-closed DAO verdicts, `staging` + `main` base targets, `AUD-05` `prComments` `METARANG-STAGE-K6-EVIDENCE`, and `STAGED_ON_STAGING` -> `MERGED` advancement.

## خلاصه معماری فنی (فارسی)
۱. **تثبیت Control-Plane و Cloud Logging:** افزودن آرتیفکت‌های ریشه `ledger/` به `STAGE_PATHS` در `build-science-resume.yml` و استخراج `gcp_project_id` همراه هدر `X-Goog-User-Project` در `apps_script_client.py`.
۲. **خزنده ۱۳ سطحی حد تأثیر و موتور رأی‌گیری ۲۴ ساعته DAO:** اعتبارسنجی امتیاز و سطح شهروندی از `api.metarang.com/api/citizen/{code}` با محافظت در برابر جعل هویت (`SPOOF_REJECTED`)، سوخت تصاعدی، و انتشار خودکار بحث `PROMPT-WAVE-01` توسط ربات حاکمیتی در مخزن `dao-governance`.
۳. **ارتقای قرارداد شیت مرکزی به ۱۳ تب و میزکار `Q-01..Q-12`:** افزودن تب `DAO_Prompt_Votes`، توسعه سوالات انسانی به `Q-01..Q-12` همراه کارت شمارش آرای DAO و قبولی کامل شبیه‌ساز `AE-SIM-04`.
۴. **دروازه زنده رأی DAO و چرخه دو مرحله‌ای `GOV-STAGE-11`:** بررسی بدون کش وضعیت رأی DAO، پشتیبانی از ادغام در `staging` (`STAGED_ON_STAGING`) و ارتقای رسمی `staging -> main` با احراز شواهد `AUD-05` (`METARANG-STAGE-K6-EVIDENCE`).

## Local Verification Commands
```bash
node --test worker/test/sheets-modules-simulator.test.mjs
npm --prefix worker test && (cd worker && npx wrangler deploy --dry-run)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. pytest -q tests/
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check
```
