# MR-SSO-SEC-01 — Accountability Ledger Initialization & Pre-Purge Attribution (`INC-2026-001`)

> **Task-UID:** `MR-SSO-SEC-01` · **Incident ID:** `INC-2026-001`  
> **Parent Hub Issue:** `WORLD-OF-METARANG/task-hub#108` · **Target Repo Issue:** `WORLD-OF-METARANG/sso-core#55`  
> **Governance Protocol:** `GOV-PROTO-2026-001` (`WORLD-OF-METARANG/executive-specs/governance/ACCOUNTABILITY_AND_SURGICAL_PURGE_PROTOCOL.md`)  
> **Purge Authorization:** `Purge-Authorized-By: Hossein Qadiri | @hosseinqadiri | Citizen-ID: HM-2000001`

---

## English Deliverable Summary

This task-hub deliverable initializes the machine-readable open-source engineering accountability ledger (`ledger/accountability-log.json`) and its automated unit test suite (`tests/test_accountability_ledger.py`) without modifying `worker/**`, permanently archiving the pre-purge git attribution and deletion resume record for **`INC-2026-001`** (`WORLD-OF-METARANG/sso-core`) prior to surgical blob excision via `git filter-repo`:

- **`ledger/accountability-log.json` (schema `1.0.0`):**
  - Codifies the 6-part `GOV-PROTO-2026-001` parameters (`CRITICAL: -800 XP`, `HIGH: -400 XP`, `MEDIUM: -150 XP`, repeat escalation `1.0x / 1.5x / 2.25x / 3.5x`, `33%` Reviewer/Merger `Preview Miss` liability, `75%` `Self-Remediated` forgiveness, and `1.75x`–`2.5x` Finder Bounty).
  - Stages `INC-2026-001` with full pre-purge commit/PR attribution (`@mraura-dev`, `citizen_id: "PENDING_CITIZEN_BINDING"`, commits `9e562ea0b743c6a64e0ee1e5895888afc9a748b1` & `2e104bb1f34db13479b7d00139e491dd034d26f4`, PR `#27` self-merged and PR `#29` `Preview Miss` `-264 XP` on `@hosseinqadiri` / `HM-2000001`), exact byte sizes and SHA-256 digests of the 3 purged dumps, `purge_authorized_by: "HM-2000001 (@hosseinqadiri)"`, and `resume_sync_status: "STAGED_FOR_PROFILE_ENGINE"`.
  - **Strict Redaction Verified:** Zero raw email addresses, password hashes, PII rows, or OAuth client secrets from the SQL dumps are stored.
- **`tests/test_accountability_ledger.py`:** Validates JSON schema, protocol constants, SHA-256 and commit SHA formats, `33%` Preview Miss arithmetic, and redaction invariants.

### Local Verification Commands
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 -m json.tool ledger/accountability-log.json > /dev/null
```

---

<div dir="rtl" lang="fa-IR">

## خلاصه فارسی تحویل تسک (`MR-SSO-SEC-01` / `INC-2026-001`)

این تحویل در مخزن `WORLD-OF-METARANG/task-hub` (بدون هیچ‌گونه تغییر در پوشه `worker/**`) دفتر کل ساختاریافته پاسخگویی مهندسی (`ledger/accountability-log.json`) و تست‌های واحد اعتبارسنجی آن (`tests/test_accountability_ledger.py`) را مطابق پروتکل حاکمیتی **`GOV-PROTO-2026-001`** راه‌اندازی می‌کند:

- ثبت دائمی و پیش از پاک‌سازی پرونده **`INC-2026-001`** مربوط به افشای ۳ فایل دامپ MySQL در مخزن عمومی `WORLD-OF-METARANG/sso-core` (`task-hub#108` / `sso-core#55`).
- ثبت دقیق نویسنده مسئول (`@mraura-dev` با وضعیت `PENDING_CITIZEN_BINDING` و جریمه پایه `-800 XP`)، سهم `33%` مسئولیت مشترک ادغام‌کننده (`Preview Miss` بر روی PR `#29` برای `@hosseinqadiri` / `HM-2000001`)، ضریب بخشودگی خوداصلاحی `75%`، مجوز اجرایی `HM-2000001 (@hosseinqadiri)` و وضعیت `STAGED_FOR_PROFILE_ENGINE` جهت همگام‌سازی خودکار با موتور رزومه.
- تایید کامل اصل محرمانگی و حذف داده‌های حساس (عدم وجود هرگونه هش `bcrypt`، ردیف PII یا دستور `INSERT INTO` در دفتر کل).

</div>
