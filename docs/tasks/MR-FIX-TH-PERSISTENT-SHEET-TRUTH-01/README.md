# Task Deliverable Handoff — `MR-FIX-TH-PERSISTENT-SHEET-TRUTH-01`

- **Task-UID:** `MR-FIX-TH-PERSISTENT-SHEET-TRUTH-01` (`WORLD-OF-METARANG/task-hub#326`)
- **Epic-UID:** `EP-INFRA-01` · **Science-Branch:** `SCI-02` (`architecture-topology`)
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)

## Technical Architecture (English)
1. **Permanent XP & Intake Persistence (Tabs 7 & 10):** `github_parity_backfill.py` parses `METARANG-HUB-META` JSON blocks (`task-hub#315..#320` for `HM-2000011` `@benyamindeveloper` + `#321..#326`), backfills cross-L0 merged completions, and remaps retired `perf-k6-agent` -> `audit-engine` (`RepoJoinOK == B2`). `sync-master-google-sheet.yml` removes silent `app-token` failure masking and snapshots/rebuilds all ledgers + resumes across rebase-conflict retries.
2. **Monotonic DAO Vote Guard (Tab 4):** `dao_prompt_discussions.py` (`merge_monotonic_dao_prompt`) and `matrix_merger.py` preserve verified voters monotonically (`Approve=4 | Net>=304`).
3. **Latest 42-Repo Audit Version (Tabs 8 & 9):** `core_tabs.py`, `matrix_merger.py`, `sync_master_sheets_ledgers.py`, and `ledger/audit-summary-latest.json` resolve `AUDIT-v2026.12.28-R4` chronologically without `R3` fallbacks.
4. **Live 42-Repo Failure Harvester (Tab 17):** `compile_sheets_manifest.py` wires `allow_network=True` on live CI runs while keeping `--offline`/`--check` deterministic.
5. **100% Top Monitors, `AUTO-086..090` & `capture-3d-preview.yml`:** `Issues_Queue!E2` sums 100% of statuses to `B2`, `Remediation_Waves!M2` clarifies `WavePRs` vs `TopWave`, unlocked Row-2 bounds are tightened, 5 missing workflows are registered in Tab 16, and `capture-3d-preview.yml` + `metarang-core.yml` are hardened.

## گزارش معماری تحویلی (فارسی)
پایداری دائمی امتیازات `Contributors_Master` و ایشوهای `Issues_Queue` (`#315..#320` با شناسه `HM-2000011` و ایشوهای جدید)، گارد یکنواخت آرای DAO (`Net>=304`)، حذف فال‌بک هاردکد `R3` و ارتقا به `AUDIT-v2026.12.28-R4`، برداشت زنده خطاهای ۴۲ مخزن در تب ۱۷، شمارش ۱۰۰٪ وضعیت‌ها در `Issues_Queue!E2`، ثبت ۵ ورک‌فلوی `AUTO-086..090` در تب ۱۶، و ایمن‌سازی `capture-3d-preview.yml` و `sync-master-google-sheet.yml` پیاده‌سازی و قفل تستی شد.

## Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 pytest -v tests/
npm --prefix worker test
PYTHONDONTWRITEBYTECODE=1 python3 -B ../core-algorithms/scripts/extract_org_algorithms.py --check
```
