# GEMINI.md — Canonical AI Agent & Gemini CLI Context (`WORLD-OF-METARANG/audit-engine`)

## 1. Repository Role, Stack & Cross-Repo Topology
- **Repository:** `WORLD-OF-METARANG/audit-engine`
- **Architectural Domain:** DevSecOps & Git Governance
- **Primary Technology Stack:** Python/TypeScript/k6/SVG Badges
- **Governance Intake Mode:** Single-Point-Of-Entry (task-hub) (`WORLD-OF-METARANG/task-hub`)
- **Connected Topology Dependencies:** Core root contract/infrastructure node

## 2. Issue-First Workflow & 4 Zero-Override Hard Gates (`ci-actions@v2`)
- **No Direct Main Commits:** Every change requires an approved `Task-UID` in `WORLD-OF-METARANG/task-hub`.
- **DCO & Specialist Attribution:** Commit with `git commit -s` and declare `Task-UID`, `Citizen-ID`, and `Closes WORLD-OF-METARANG/...#<issue>` in the Pull Request body.
- **Mandatory Hard Gates:** `governance` (DCO + Conventional Commit + Citizen-ID), `auto-ci` (lint, typecheck, unit tests, JSON/GeoJSON checks), `security-gate` (Gitleaks, Semgrep SAST, Trivy, 40-char Action SHAs), and `ai-spec-gate` (`gemini-spec-hard-gate`).

## 3. Task Handoff (`docs/tasks/<TASK-UID>/README.md`) & 7-Language Parity
- Document every task deliverable in `docs/tasks/<TASK-UID>/README.md` with bilingual (English + Persian) technical architecture, exported schemas/APIs/ABIs, and local verification commands.
- Maintain 7-locale parity (`en, fa, ar, ru, zh, tr, ja`; RTL baseline for `fa, ar`) aligned with `WORLD-OF-METARANG/i18n-engine` and `WORLD-OF-METARANG/shared-contracts`.

## 4. Autonomous Gemini CLI & Edge MCP Integration (`/mcp/dev`)
- Configure `.gemini/settings.json` using MCP resource `metarang://cli/gemini-config` on `WORLD-OF-METARANG/ai-mcp-server`.
- Invoke `dev_analyze_task_spec`, `dev_inspect_shared_contract`, and `dev_get_repo_topology_impact` (`CodeGraphRPC`) before modifying cross-repository interfaces.
