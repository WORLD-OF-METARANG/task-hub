# Task Handoff — `MR-PATH1-STEP3-ZERO-HARDCODE-10TAB-SHEETS-AND-ABOUT-SCHEMA`

- **Task-UID:** `MR-PATH1-STEP3-ZERO-HARDCODE-10TAB-SHEETS-AND-ABOUT-SCHEMA`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)
- **Master Hub Issue:** `WORLD-OF-METARANG/task-hub#152`

## English Summary
1. **Preflight & `AE-MOD-01..04` Parity:**
   - Exposed Chief Architect's 12 ratified Bucket-2 parameters (`B2-01..B2-12`) inside `scripts/metarang_preflight.py`.
   - Enforced `AE-MOD-01`, `AE-HC-02`, `AE-ISO-03`, and `AE-SIM-04` inside `worker/src/arbitration-council.js` with full parity against Living Constitution `v2.3.0` (`tests/test_constitution_arbiter_parity.py` & `worker/test/ae-mod-arbitration.test.mjs`).
2. **Bilingual GitHub `About` Metadata Registry (`schema/repo-registry.json` + `schema/repo-registry.schema.json`):**
   - Populated standardized `about_description` (`<EN Role & Stack> | <عنوان و نقش فارسی>`, `<= 230` chars, zero legacy wording), canonical `homepage_url`, and normalized lowercase `topics` (`5..10` including `metarang`) across all dynamically registered active repositories.
3. **Declarative 10-Tab Master Sheet Contract & Manifest Compiler:**
   - Created `schema/master-sheet-contract.json` and modular `scripts/compile_sheets_manifest.py` (`scripts/sheets_compiler/*`, every file `<= 300 LOC`) generating `ledger/sheets/manifest.json` + 10 SHA-256 verified tab payloads (`Discussions_Queue`, `Repo_Registry`, `Issues_Queue`, `Dashboard_Summary`, `Repo_Readmes_Master`, `Org_Audit_Snapshots`, `Contributors_Master`, `Forensic_Bugs_Tracker`, `Historical_Tasks_Catalog`, `Core_Algorithms_Registry`).
4. **5 Generic Zero-Hardcode `.gs` Micro-Modules (`<= 140 LOC` each) + Node `vm` Simulator:**
   - Retired monolithic `scripts/google-sheets-oneway-discussions-sync.gs` and shipped `scripts/sheets-modules/00..04_*.gs` verified via `worker/test/sheets-modules-simulator.test.mjs`.
5. **GCP Service Account Live Sync Engine:**
   - Added `scripts/push_master_sheet_gcp.py` + SHA-pinned `.github/workflows/sync-master-google-sheet.yml` using `GCP_SHEETS_SA_KEY_JSON` & `MASTER_SHEET_PUBLIC_URL`, preserving `P2:U` and `=...` formulas, handling legacy owner-only `HTTP 403` gracefully per-tab, and persisting `#gid` deep-links to `ledger/sheets/public-tab-links.json`.

## خلاصه فارسی
<div dir="rtl">

متادیتای دوزبانه About تمام مخازن فعال در `schema/repo-registry.json` تثبیت شد، قرارداد اعلانی ۱۰ تب گوگل‌شیت (`schema/master-sheet-contract.json`) و کامپایلر `scripts/compile_sheets_manifest.py` پیاده‌سازی گردید، فایل یکپارچه قدیمی `.gs` بازنشسته و با ۵ ماژول خرد بدون هاردکد (`<= 140 LOC`) و شبیه‌ساز Node `vm` جایگزین شد، و موتور همگام‌سازی زنده GCP Service Account به همراه ورک‌فلو `sync-master-google-sheet.yml` و قواعد `AE-MOD-01..04` در Worker مستقر شد.

</div>

## Local Verification
```bash
npm --prefix worker test
python3 -B -m unittest discover -s tests -v
python3 -B scripts/compile_sheets_manifest.py --check
```
