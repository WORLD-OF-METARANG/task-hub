# WORLD-OF-METARANG — Central Task, Governance & XP Hub (`task-hub`)

The **Single Point of Entry** for all engineering tasks, features, cross-repo epics, and XP ledger tracking across the **WORLD-OF-METARANG** ecosystem (31+ active repositories).

> **Org-Wide Policy:** Manual task and feature creation is blocked in all other repositories (UI Bug-Only templates + `reusable-issue-guard.yml` in `ci-actions@v2`). Only **bug reports** (`bug`) are opened directly in code repositories.

## 1. Automated Task Lifecycle
1. **Create Task:** Open an issue here using one of the 6 domain templates below.
2. **Schema & UID Validation:** `validate-task-schema.yml` verifies required fields, Acceptance Criteria, and security specs, and assigns an official `Task-UID`.
3. **Sheet Sync & Multi-Repo Distribution:** Tasks sync with the central Google Sheet (`apps-script/`) and distribute linked sub-issues to target repositories.
4. **AI Spec & Security Gates (`ci-actions@v2`):** Pull requests referencing `Task-UID` are audited by `gemini-spec-hard-gate` and `reusable-security-gate.yml`.
5. **XP Ledger & Resume:** Approved PRs automatically update `ledger/`, `contributors/`, and `sciences/`.

## 2. Official Task Templates (`.github/ISSUE_TEMPLATE/`)
| Template | Domain |
| :--- | :--- |
| `01-ui-ux-task.yml` | UI/UX Design & Figma |
| `02-frontend-task.yml` | Next.js / React / Web |
| `03-backend-task.yml` | Go / gRPC / Laravel / APIs |
| `04-3d-unity-task.yml` | Unity 6 / 3D Assets / Multiverse Server |
| `05-blockchain-ai-security.yml` | Solidity / DeFi / AI / DevSecOps |
| `06-cross-repo-epic.yml` | Multi-Repository Epics & Sub-Issues |

## 3. Repository Structure
* `schema/` — Architecture graph, repo registry, and task schema definitions
* `ledger/` & `contributors/` — Automated XP ledger and citizen contribution records
* `apps-script/` & `worker/` — Google Sheets sync and automation workers
* `sciences/`, `standards/`, `docs/` — Technical tracks, governance standards, and visuals
* `config/`, `scripts/`, `templates/` — Core configurations and helper scripts

---

## خلاصه اجرایی (فارسی)

مخزن **`task-hub`** تنها مرجع رسمی تعریف، تحلیل، شماره‌گذاری (`Task-UID`) و امتیازدهی (XP) تمامی تسک‌ها و فیچرهای سازمان **`WORLD-OF-METARANG`** است. در تمامی ۳۱ مخزن دیگر سازمان، ثبت دستی تسک و فیچر در سطح رابط کاربری و API مسدود شده و فقط **گزارش باگ** مجاز است.

هر تسک پس از ثبت در یکی از ۶ قالب تخصصی بالا، توسط `validate-task-schema.yml` اعتبارسنجی شده، با گوگل شیت مرکزی همگام‌سازی می‌شود، در صورت نیاز روی مخازن هدف به‌صورت ساب‌ایشو توزیع می‌گردد و پس از پاس شدن گیت‌های هوشمند و امنیتی **`ci-actions@v2`**، امتیاز آن به‌صورت خودکار در `ledger/` ثبت می‌شود.
