# Task Handoff — `MR-GOV-WAVE02-CLOSURE-INC27` (`task-hub#289`)

## English Architecture Summary
- **Wave-02 Full Closure & Wave-03 Promotion:** Reconciled all 12 `GOV-WAVE-02` `task-hub` issues (`#165`, `#273..#283`) and 10 target-repo sub-issues across `core-algorithms` (`PR #25`) and `code-graph` (`PR #26`), crediting all 12 XP completions to `HM-2000001` and promoting `GOV-WAVE-03` (`1/2 multiverse-foundation`, `2/2 dao-governance`) to the top active wave row in `Remediation_Waves` and `Inquiry_Prompt_Bench`.
- **`INC-27` Guardrail & Tab 17 Parity:** Logged `FAIL-014` (`PR #287` `AE-SIM-04` simulator parity veto) and `FAIL-015` (`q_exec` completion-schema guard) in `ledger/execution-failures-ledger.json` (`linked_guardrail_id: INC-27`), enforced `_valid_q_exec()` (`[0.5, 2.0]`) + `Closes task-hub#<num>` UID mapping in `scripts/sheets_compiler/wave_merge_backfill.py`, updated `bot1002_periodic_runs_health` to `VERIFIED_SLA_OK`, and imported the `65/65 covered` `Core_Algorithms_Registry` catalog.
- **Verification:** `npm --prefix worker test` && `PYTHONDONTWRITEBYTECODE=1 pytest -v tests/` && `python3 -B scripts/compile_sheets_manifest.py --check --offline`.

## خلاصه معماری (فارسی)
- **تکمیل کامل موج `GOV-WAVE-02` و ارتقای `GOV-WAVE-03`:** همگام‌سازی کامل ۱۲ ایشوی `task-hub` (`#165` و `#273..#283`) و ۱۰ زیر-ایشوی مخازن `core-algorithms` (`PR #25`) و `code-graph` (`PR #26`)، ثبت ۱۲ امتیاز XP برای `HM-2000001`، به‌روزرسانی کاتالوگ ۶۵ الگوریتم (`65/65 covered`) و ارتقای موج `GOV-WAVE-03` (`multiverse-foundation` و `dao-governance`) به ردیف اول فعال در تب‌های `Remediation_Waves` و `Inquiry_Prompt_Bench`.
- **گاردریل `INC-27` و سلامت دوره‌ای `BOT-1002`:** ثبت رخدادهای `FAIL-014` (وتوی `AE-SIM-04` در `PR #287`) و `FAIL-015` (نگهبان اسکیمای عددی `q_exec`) در تب ۱۷ (`Execution_Failures_Ledger`) و کالیبراسیون فرمول `bot1002_periodic_runs_health` به وضعیت `VERIFIED_SLA_OK`.
