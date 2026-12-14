# AI Agent Engineering Guide — `WORLD-OF-METARANG/task-hub`

This repository is part of the 39-repository **WORLD-OF-METARANG** hyperscale open-source mesh (`100M+` concurrent user architecture). Machine-readable specifications reside in `metarang.dna.json`.

## 1. Architectural Identity & Criticality
- **Layer / Group:** `core` / `Core Cortex`
- **Criticality Tier:** `tier-0-constitutional`
- **Deployment Plane:** `declarative-schema-or-ci`

## 2. Pre-Merge Atomic Refactor Guards
- **Atomic Lock Peers:** None (leaf/root)
- **Contract Source of Truth:** Cross-repo `.proto`, `OpenAPI 3.1`, and Arbitrum JSON ABIs are governed in `WORLD-OF-METARANG/shared-contracts` and consumed via `WORLD-OF-METARANG/shared-sdk`.
- **Governance Rule:** Every Pull Request MUST link an active `WORLD-OF-METARANG/task-hub` Issue (`METARANG-HUB-META`), include a valid `Citizen-ID`, check DCO/License boxes, and pass `ci-actions@v2` + `code-graph` blast-radius verification.

## 3. Mandatory Verification Commands
- Declarative JSON/YAML schema check via `ci-actions@v2`
