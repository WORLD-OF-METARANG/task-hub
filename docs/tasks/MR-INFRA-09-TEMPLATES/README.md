# MR-INFRA-09-TEMPLATES — Automated Template Generalization Engine & Bug-Only Lock Verifier (v2.3.0)

## English Summary
- **Repository:** `WORLD-OF-METARANG/task-hub` (coordinated with `WORLD-OF-METARANG/.github`)
- **Deliverables:**
  1. `scripts/generalize_approved_templates.py`: Extracts domains, labels, and schema enhancements exclusively from `APPROVED_TO_PUBLISH` records (blocking `DRAFT` / `HOLD` rows).
  2. Regenerates `.github/ISSUE_TEMPLATE/*.yml` at schema `v2.3.0` with deterministic YAML lint verification (`validate_yaml_document`).
  3. Verifies that organization-wide child templates in `WORLD-OF-METARANG/.github` retain the strict `Bug-Only` lock (`blank_issues_enabled: false` + `bug_report.yml` only).

## خلاصه فارسی
موتور تعمیم هوشمند و به‌روزرسانی خودکار تمپلیت‌های ثبت تسک در `task-hub` به نسخه `v2.3.0` همراه با محدودیت انتشار صرفاً برای وضعیت `APPROVED_TO_PUBLISH`، اعتبارسنجی ساختار YAML و حفاظت از قفل `Bug-Only` مخازن فرعی پیاده‌سازی و تست شد.
