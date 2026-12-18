# GEMINI.md — Canonical AI Engineering Context (`WORLD-OF-METARANG/contracts-sovereign-assets`)

## 1. Repository Identity & Technology Stack
- **Repository:** `WORLD-OF-METARANG/contracts-sovereign-assets`
- **Scientific & Architectural Domain:** Enterprise Platform
- **Primary Technology Stack:** Multi-Language
- **Governance Intake Policy:** single-point-of-entry (`WORLD-OF-METARANG/task-hub`)

## 2. Mandatory Issue-First & Pull Request Governance
- **Zero Direct Main Commits:** Every feature, refactor, or infrastructure update requires an approved `Task-UID` in `WORLD-OF-METARANG/task-hub` before opening a branch.
- **DCO & Attribution:** Sign off commits with `git commit -s` and include `Task-UID`, `Citizen-ID`, and `Closes WORLD-OF-METARANG/...#<issue>` in the PR body.
- **4 Mandatory Hard Gates (`ci-actions@v2`):**
  1. `governance`: Conventional Commit title, DCO sign-off, Citizen-ID, and linked Hub metadata.
  2. `auto-ci`: Lint, typecheck, unit/integration test suite, and UTF-8 JSON/GeoJSON integrity.
  3. `security-gate`: Zero-Override Gitleaks, Semgrep SAST, Trivy, stack scanners, and immutable 40-char Action SHAs.
  4. `ai-spec-gate`: Gemini Spec Hard Gate verifying deliverables against the issue Acceptance Criteria.

## 3. Handoff Documentation & 7-Language Standards
- Document every completed task under `docs/tasks/<TASK-UID>/README.md` (Bilingual English + Persian summary, I/O contracts, and verification commands).
- Align localization keys and RTL/LTR directionality (`fa, ar` RTL; `en, ru, zh, tr, ja` LTR) with `WORLD-OF-METARANG/i18n-engine` and `WORLD-OF-METARANG/shared-contracts`.

## 4. Gemini CLI & Edge MCP Federation (`/mcp/dev`)
- Connect Gemini CLI using resource `metarang://cli/gemini-config` on `WORLD-OF-METARANG/ai-mcp-server`.
- Run `dev_analyze_task_spec`, `dev_inspect_shared_contract`, and `dev_get_blast_radius` (`CodeGraphRPC`) prior to cross-repository modifications.
