# `MR-GOV-BUG-INTAKE-BOT1001-RCA-01` — Standardized Bug-Intake Scoring & `BOT-1001` Batch RCA

## Architecture & Constitutional Guardrails (`v2.9.0` · `GOV-BUGFIRST-16`)
- **Task-UID / Issue:** `MR-GOV-BUG-INTAKE-BOT1001-RCA-01` (`WORLD-OF-METARANG/task-hub#230`) · **Operator:** `@hosseinqadiri` (`HM-2000001`).
- **Store, Classify & Score First (`GOV-BUGFIRST-16`):** Registered 17 open `[BUG]` issues (`BUG-TH-FBT-ROWREF-01`, `BUG-TH-HUBMETA-PREFLIGHT-01`, and 15 `GOV-PLANE-*` defects across 10 Tier-0 governance repos) in read-only `ledger/forensic-bug-manifest.json` and `ledger/forensic-bug-dispatch-state.json` without prematurely mutating target bug code.
- **Deduplication & Queue Visibility (`W-02`/`W-03`/`W-04`):** `wave_signal_reconciler.py` deduplicates strictly by `finding_id` preferring manifest metadata; `core_tabs.py` surfaces all scored open bugs in `Issues_Queue`; `dao_prompt_discussions.py` preserves `152` Had-e-Tasar vote units across Discussions `#13` & `#15`.
- **Single-Batch `BOT-1001` Blueprints (`W-01`):** Stored 17 code-verified `<!-- METARANG-BOT1001-RCA:<finding_id> -->` blueprints in read-only `ledger/bot1001-rca-blueprints.json` for idempotent batch posting via `post_batch_issue_rca`.

## معماری و ضوابط حاکمیتی (`GOV-BUGFIRST-16`)
- ثبت، طبقه‌بندی و امتیازدهی وزنی ۱۷ باگ باز حاکمیتی در `ledger/forensic-bug-manifest.json` و صف اولویت ۱۶ تب Google Sheet پیش از تغییر کد مخازن هدف، همراه با ثبت درس‌آموخته `INC-06` و بلوپرینت‌های ریشه‌یابی `BOT-1001`.

## Verification
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/compile_sheets_manifest.py --check --offline
npm --prefix worker test && PYTHONDONTWRITEBYTECODE=1 pytest -v tests/
```
