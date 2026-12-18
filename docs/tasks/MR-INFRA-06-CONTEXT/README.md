# MR-INFRA-06-CONTEXT — Standardized `GEMINI.md`, `.gemini/settings.json` & `docs/tasks/` Context System Across All 39 Repositories

## English Summary
- **Task-UID:** `MR-INFRA-06-CONTEXT` (`WORLD-OF-METARANG/task-hub#43`)
- **Delivered Components:**
  1. `scripts/generate_org_gemini_context.py`: Stack-aware, topology-linked `GEMINI.md` generator covering all 39 active repositories from `schema/repo-registry.json` and `repo-topology/metarang.dna.json` with automated secret-leak prevention.
  2. `GEMINI.md` (root) + `context/repos/<repo>.GEMINI.md` (39 canonical per-repository context files) + `context/gemini-settings.template.json` (ready-to-use Gemini CLI `.gemini/settings.json` connecting to `/mcp/dev` and `/mcp`).
  3. `docs/tasks/README.md`: Organization-wide bilingual task handoff specification (`docs/tasks/<TASK-UID>/README.md`).
  4. `tests/test_org_gemini_context.py`: Automated test suite verifying 39/39 repository coverage, MCP resource linkage, and zero credential exposure.

## خلاصه فارسی
پیاده‌سازی کامل سامانه مهندسی زمینه هوش مصنوعی (`GEMINI.md`)، قالب تنظیمات اتصال **Gemini CLI** به سرور MCP (`context/gemini-settings.template.json`) و استاندارد مستندسازی `docs/tasks/` برای تمامی ۳۹ مخزن سازمان به همراه تست خودکار عدم نشت اطلاعات حساس انجام شد.
