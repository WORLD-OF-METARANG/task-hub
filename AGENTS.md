# AI Agent Engineering Guide — `WORLD-OF-METARANG/task-hub` (`REPO-001`)

## 0. Autonomous Preflight Bootloader
Before designing, editing, or opening Pull Requests, run live preflight discovery:
- **Local CLI Preflight:** `PYTHONDONTWRITEBYTECODE=1 python3 scripts/metarang_preflight.py --repos task-hub`
- **Offline PR HUB-META Gate:** `PYTHONDONTWRITEBYTECODE=1 python3 scripts/metarang_preflight.py --validate-pr-title "<title>" --validate-pr-body-file <path> --pr-author <login>`
- **Edge MCP Tool (`/mcp/dev`):** `metarang_get_live_governance_context({ "repos": ["task-hub"] })`
- **Living Constitution (`v2.9.0`):** `WORLD-OF-METARANG/executive-specs/constitution/governance-constitution.json`

This repository is part of the **WORLD-OF-METARANG** hyperscale open-source mesh (`100M+` concurrent user architecture; active repositories resolved dynamically from `schema/repo-registry.json`). Machine-readable specifications reside in `metarang.dna.json` (`dna_schema_version: 2.1.0`).

## 1. Architectural Identity & Criticality
- **Layer / Group:** `core` / `Core Cortex`
- **Criticality Tier:** `tier-0-constitutional` (`GNU AGPL-3.0-only`)
- **Deployment Plane:** `declarative-schema-or-ci` + `cloudflare-edge-worker` (`worker/`)

## 2. Pre-Merge Atomic Refactor Guards
- **Atomic Lock Peers:** `ci-actions`, `github-bale-router`, `repo-topology`, `code-graph`, `audit-engine`, `executive-specs`, `metarang-media`
- **Contract Source of Truth:** Cross-repo `.proto`, `OpenAPI 3.1`, and Arbitrum JSON ABIs are governed in `WORLD-OF-METARANG/shared-contracts` and consumed via `WORLD-OF-METARANG/shared-sdk`.
- **Governance Rule:** Every Pull Request MUST link an active `WORLD-OF-METARANG/task-hub` Issue (`METARANG-HUB-META`), include a valid `Citizen-ID`, check DCO/License boxes, and pass `ci-actions@v2` + `code-graph` blast-radius verification.

## 3. Mandatory Verification Commands
- `npm --prefix worker test`
- `PYTHONDONTWRITEBYTECODE=1 pytest -v tests/`
