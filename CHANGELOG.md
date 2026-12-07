# Changelog — WORLD-OF-METARANG/task-hub

All notable changes to the MetaRang Task Hub, automation worker, template schemas, and scoring governance are documented here following [Semantic Versioning](https://semver.org/).

## [v2.1.0] - 2026-12-07
### Added
- **WORLD-OF-METARANG Migration Support:** Full registry of all 29 repositories with short international slugs (`web-nextjs`, `app-reactjs`, `core-microservices`, `ui-ux`, `assets-3d-models`, etc.) and 6-parent / 19-child nested team RBAC mapping.
- **GitHub App RS256 JWT Authentication:** Native Web Crypto API JWT signing in Cloudflare Worker (`worker/src/index.js`) replacing legacy Personal Access Tokens.
- **Zero-Touch Repo Provisioner:** Automatically injects `metarang-core.yml`, enables Squash/Auto-Merge, locks `main` (1 approval + 3 Hard Gates), assigns owning teams, and registers any newly created or transferred repository.
- **Template Versioning, Archival & Safe Auto-Merge:** Archives previous schema versions under `schema/templates-archive/` and opens auto-merging validation PRs with conflict guard checks (`field_level: mandatory | optional` & `parser_key`).
- **Gemini AI Evaluation Reports:** Extracts `<!-- METARANG-AI-REVIEW ... -->` metadata, counts review rounds and SLA adherence, calculates `Q_exec`, and persists individual reports in `contributors/evaluations/<HM-ID>/<TASK_UID>.md`.
- **Clean-Slate Wave Transfer Script:** `scripts/clean_slate_transfer_prep.py` automates archive tagging (`archive/pre-migration-v0`), `dev -> staging` rename, legacy `.github/` wipe, `metarang-core.yml` injection, legacy issue archival, license alignment, and branch protection while preserving 100% of Releases.

## [v2.0.0] - 2026-12-04
### Added
- Initial architecture for centralized Task Hub, 7 science branches, 5-tab Control Center workbook, and KPI scoring matrix on legacy `iranpsc`.
