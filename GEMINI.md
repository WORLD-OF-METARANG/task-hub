# GEMINI.md — Canonical AI Agent & Gemini CLI Context (`WORLD-OF-METARANG/task-hub`)

## 0. Autonomous Preflight Bootloader (Self-Discovering Governance Context)
Before designing, editing, or opening Pull Requests in any `WORLD-OF-METARANG` repository, autonomous AI agents (Antigravity / Gemini CLI) MUST extract live governance laws, contract boundaries, active `TH-04` leases, forensic dossiers, and registered algorithms directly from the repositories instead of relying on static prompt memory:
- **Local CLI Preflight:** `python3 ../task-hub/scripts/metarang_preflight.py --repos task-hub`
- **Edge MCP Tool (`/mcp/dev`):** `metarang_get_live_governance_context({ "repos": ["task-hub"] })`
- **Living Constitution:** `WORLD-OF-METARANG/executive-specs/constitution/governance-constitution.json`

## 1. Repository Role, Stack & Cross-Repo Topology
- **Repository:** `WORLD-OF-METARANG/task-hub`
- **Architectural Domain:** Enterprise Platform
- **Primary Technology Stack:** Multi-Language
- **Governance Intake Mode:** master-hub-entry (`WORLD-OF-METARANG/task-hub`)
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

---

<!-- METARANG-GOV-GRAPH:START -->
## Live Governance Graph & Agent Preflight (`v2.6.0`)
- **Preflight CLI:** `python3 ../task-hub/scripts/metarang_preflight.py --repos task-hub --format markdown --live-leases`
- **Edge MCP Tool:** `metarang_get_live_governance_context({ "repos": ["task-hub"] })`
- **Living Constitution:** [`governance-constitution.json`](https://github.com/WORLD-OF-METARANG/executive-specs/blob/main/constitution/governance-constitution.json) (`v2.6.0` · `AE-MOD-01`, `AE-HC-02`, `GOV-STAGE-11`, `GOV-RCA-12`, `GOV-PRIV-13`, `GOV-DATA-14`, `GOV-AUTONOMY-15`)
- **GOV-STAGE-11 Branch Rule:** Non-Dokploy repository (`dokploy_stage_enabled: false`): open DCO-signed PRs directly against `main` with `ci-actions@v2` gates.
- **Upstream Providers:** `ci-actions`, `code-graph`, `repo-topology`, `ui-ux` · **Downstream `LOCKSTEP` Consumers:** `.github`, `ai-mcp-server`, `audit-engine`, `ci-actions`, `code-graph`, `core-algorithms`, `executive-specs`, `multiverse-foundation`
- **Cataloged `ALG-*` Guards (`CG-ALGO-01`):** `ALG-DAO-04`, `ALG-DAO-05`, `ALG-XP-01`, `ALG-XP-02`, `ALG-XP-03`, `ALG-XP-04`, `ALG-MFL-05`, `ALG-MFL-06`, `ALG-SEC-06` ([registry](https://github.com/WORLD-OF-METARANG/core-algorithms/blob/main/catalog/algorithms-registry.json))
- **Local Verification Commands:** `npm --prefix worker test` && `pytest -v tests/`
- **Master Google Sheet (10 Live Commenter Tabs):** [Discussions_Queue](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1003#gid=1003) · [Repo_Registry](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=0#gid=0) · [Issues_Queue](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1002#gid=1002) · [Dashboard_Summary](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1001#gid=1001) · [Repo_Readmes_Master](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=656180027#gid=656180027) · [Org_Audit_Snapshots](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1005#gid=1005) · [Contributors_Master](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=483767247#gid=483767247) · [Forensic_Bugs_Tracker](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=491700838#gid=491700838) · [Historical_Tasks_Catalog](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=25717900#gid=25717900) · [Core_Algorithms_Registry](https://docs.google.com/spreadsheets/d/1kl5UEoJtUgxh6dbB0bJGO4TcqtfdxfSO4j-r-L9JrFk/edit?usp=sharing&gid=1804485187#gid=1804485187)
<!-- METARANG-GOV-GRAPH:END -->
