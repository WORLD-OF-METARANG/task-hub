# Task Deliverable — `MR-GOV-SHEETS-WAVES-MERGE-01`

## 1. Architecture Summary (English)
- **Task-UID:** `MR-GOV-SHEETS-WAVES-MERGE-01` · **Issue:** `WORLD-OF-METARANG/task-hub#209` · **Citizen-ID:** `HM-2000001`
- **12-Tab Decentralized Master Sheet (`schema/master-sheet-contract.json`):**
  - `0: Dashboard_Summary` (`sheetId: 1001` preserved): uncluttered macro command deck, 21 reserved Zone C rows above `tier2_start_row`, 6 charts (`1001..1006`) repositioned via `updateEmbeddedObjectPosition`.
  - `1: Remediation_Waves` (`remediation_waves_tab.py`): 18-column 1:1 PR ledger in topological `MERGE_SEQ` (`"1/3".."3/3"`), `RAW` writes, `BOOLEAN` checkbox on `P2:P<last_row>`, durable `ledger/wave_execution_state.json`.
  - `2: Inquiry_Prompt_Bench` (`inquiry_prompt_tab.py`): `Q-01..Q-10` human inquiry table (`Rows 1..13`) + live synthesized Antigravity output prompt directly underneath in `B16` and baseline snapshot in `B17`.
  - `3..11`: existing 9 tabs preserving title-resolved `sheetId`s.
- **8-Scope `.gs` Sync & `HB-03`-Safe `GAS-ERR-*` Collector:** `apps_script_client.py` + `apps_script_ops.py` (`http.client.HTTPSConnection`, content-addressed `ledger/apps_script_health.json`), `06_WaveMergeBootstrap.gs`, `07_WaveMergeDispatcher.gs`.
- **Decentralized Edge Merge Engine (`worker/src/sheets-merge-gates.js`, `worker/src/sheets-merge-dispatcher.js`):** Constant-time HMAC, `mergeable_state === "clean"`, upstream `main` CI check-run settlement, `didCiCheckRunsPass` + 5 constitutional gates, live `evaluateFiveVaultArbitration` + `evaluateCrossRepoConsumerArbiters` quorum, bot `APPROVED`, trailer-preserving squash merge (`0` `--admin`), and post-merge `reconcile_forensic_bug_closures.py` loop.

## ۲. خلاصه معماری فنی (فارسی)
- ارتقای شیت مرکزی حاکمیت به ۱۲ تب غیرمتمرکز: تب ۰ (`Dashboard_Summary`) مختص تله‌متری کلان و ۶ نمودار زنده، تب ۱ (`Remediation_Waves`) دفتر کل ۱:۱ پول‌ریکوئست‌ها با ترتیب توپولوژیک `MERGE_SEQ` و چک‌باکس ادغام، و تب ۲ (`Inquiry_Prompt_Bench`) جدول گام‌به‌گام ۱۰ پرسش معماری (`Q-01..Q-10`) به همراه پرامپت خروجی سنتزشده زنده دقیقاً در زیر جدول (`B16`/`B17`).
- همگام‌سازی بدون آسیب‌پذیری SAST ماژول‌های Apps Script (`00..07`) با ایزوله‌سازی خطا برای پایداری مانیتور `HB-03` و ذخیره‌سازی مبتنی بر محتوا در `ledger/apps_script_health.json`.
- موتور ادغام غیرمتمرکز Cloudflare Worker با اعتبارسنجی زنده ۵ داور + داور مصرف‌کننده، ۵ گیت قانون اساسی، تایید بات حاکمیت، ادغام Squash با حفظ کامل DCO/Trailerها بدون `--admin` و بازمحاسبه خودکار بسته‌شدن باگ‌ها پس از ادغام.

## 3. Local Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. pytest -q tests/
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check --offline
npm --prefix worker test && (cd worker && npx wrangler deploy --dry-run)
```
