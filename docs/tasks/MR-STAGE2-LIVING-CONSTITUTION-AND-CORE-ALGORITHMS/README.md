# Task Handoff — `MR-STAGE2-LIVING-CONSTITUTION-AND-CORE-ALGORITHMS` (`WORLD-OF-METARANG/task-hub`)

- **Task-UID:** `MR-STAGE2-LIVING-CONSTITUTION-AND-CORE-ALGORITHMS`
- **Citizen-ID:** `HM-2000001` (`@hosseinqadiri`)
- **Master Hub Issue:** `Closes WORLD-OF-METARANG/task-hub#141`

## English — Architectural Deliverables
1. **Self-Discovering Preflight Context Engine (`scripts/metarang_preflight.py`)**:
   - Dynamically loads `executive-specs/constitution/governance-constitution.json`, `task-hub/schema/repo-registry.json` (zero hardcoded repo counts), `repo-topology/topology/edges.json`, `audit-engine/catalog/dossier-url-index.json`, `core-algorithms/catalog/algorithms-registry.json`, `code-graph` symbols, repo directory/test patterns, CI gates, and live `TH-04` leases.
   - Supports both `--format json` and `--format markdown`.
2. **Modular Algorithm Drift Monitor & Post-Merge Dispatchers (`worker/src/algorithm-drift-monitor.js`, `arbitration-council.js`, `index.js`)**:
   - Enforces Rule `CG-ALGO-01` inside `arbiter:repo-topology-code-graph` with bilingual Algorithm Impact Notice (0 `PATCH` edits, strictly append-only timeline, 0 KV writes via in-memory isolate cache).
   - Dispatches `repository_dispatch` (`algorithm-registry-sync`) to `WORLD-OF-METARANG/core-algorithms` on merged PRs touching registered/candidate algorithms, and `constitution-refresh` to `WORLD-OF-METARANG/executive-specs` on Control-Plane governance merges.
3. **Autonomous Preflight Bootloader & Constitution Parity Tests**:
   - Updated `scripts/generate_org_gemini_context.py`, `GEMINI.md`, `AGENTS.md`, and `context/repos/*.GEMINI.md`.
   - Added `tests/test_constitution_arbiter_parity.py` and `worker/test/stage2-cg-algo-01-and-post-merge-sync.test.mjs`.

<div dir="rtl">

## فارسی — خلاصه تحویل مهندسی
۱. **موتور پیش‌پرواز خودکاشف (`scripts/metarang_preflight.py`)** برای استخراج زنده قانون اساسی، الگوهای معماری مخزن، مصرف‌کنندگان پایین‌دستی، صف `TH-04`، پرونده‌های جرم‌شناسی و الگوریتم‌های ثبت‌شده در `core-algorithms`.
۲. **ماژول پایش انحراف الگوریتمی (`worker/src/algorithm-drift-monitor.js`)** شامل قاعده `CG-ALGO-01` در شورای داوری و ارسال خودکار `algorithm-registry-sync` و `constitution-refresh` پس از ادغام بدون نوشتن در KV و با صفر ویرایش `PATCH`.
۳. **تست‌های هم‌ترازی قانون اساسی و بوت‌لودر پیش‌پرواز** در `GEMINI.md`، `AGENTS.md` و اسکریپت تولید زمینه مخازن.

</div>

## Local Verification Commands
```bash
python3 -B scripts/generate_org_gemini_context.py --check
python3 -B -m pytest -v tests/
npm --prefix worker test
```
