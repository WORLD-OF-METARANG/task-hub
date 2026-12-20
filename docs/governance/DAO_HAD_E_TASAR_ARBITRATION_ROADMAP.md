# ⚖️ Had-e-Tasar DAO Arbitration & 5-Vault Control-Plane Governance Roadmap
# نقشه راه معماری و پیاده‌سازی شورای داوری حاکمیتی و دادگاه دائوی «حد تأثیر» (`Had-e-Tasar`)

> **Task-UID:** `MR-ARBITRATION-GATE-AND-MEDIA-FIX-01` (staged inside `WORLD-OF-METARANG/task-hub#115`, linked to `Refs WORLD-OF-METARANG/task-hub#120`)  
> **Author:** Principal Enterprise Architect & Chief Governance Engineer (`@hosseinqadiri` · Citizen-ID `HM-2000001`)  
> **Constitutional Scope:** `task-hub`, `ci-actions`, `repo-topology`, `code-graph`, `audit-engine`, `executive-specs`, `github-bale-router`, `core-algorithms`, `dao-governance`, `token-psc`  
> **License:** `GNU AGPL-3.0-only`

---

## 🌐 Executive Overview | چشم‌انداز اجرایی (EN + FA)

**English:**  
As `WORLD-OF-METARANG` scales dynamically from `40` to `N (500+)` repositories and tens of thousands of open-source contributors, Pull Request review cannot remain either an unguarded rubber stamp or a centralized human bottleneck. This specification defines a **three-phase evolutionary arbitration architecture** that starts immediately with deterministic **5-Vault Control-Plane Bot Arbitration & Veto (`Phase A`)**, bridges into **Hybrid Bot + Had-e-Tasar Human Specialist Quorums (`Phase B`)**, and culminates in a **Full On-Chain / Cloudflare Edge DAO Arbitration Court (`Phase C`)** anchored to `core-algorithms/03-governance-had-e-tasar`, `dao-governance/workers/index.ts`, `HadETasarEngine.sol`, and `Preview Miss (33%)` accountability telemetry.

**فارسی:**  
با مقیاس‌پذیری پویای اکوسیستم `WORLD-OF-METARANG` از `۴۰` به `N (۵۰۰+)` مخزن و پیوستن هزاران مشارکت‌کننده متن‌باز، فرآیند داوری Pull Request نه می‌تواند بدون گارد ساختاری رها شود و نه می‌تواند در گلوگاه انسانی متمرکز بماند. این سند یک **معماری سه‌فازی تکاملی داوری** را تدوین می‌کند که هم‌اکنون با **شورای ۵ داور کنترل‌پلین و حق وتو (`فاز A`)** فعال می‌شود، در **فاز B** به **اجماع ترکیبی (ربات‌های کنترل‌پلین + متخصصان انسانی وزن‌دهی‌شده با حد تأثیر)** ارتقا می‌یابد، و در **فاز C** به **دادگاه کامل داوری دائو روی زنجیره/لبه (`dao-governance`)** متصل به `HadETasarEngine.sol`، الگوریتم ضدتبانی و شاخص `Preview Miss (33%)` می‌رسد.

```mermaid
flowchart LR
    A["Phase A (Active Now)<br/>5-Vault Control-Plane Bot Council<br/>governance-arbitration-quorum<br/>Zero-Override VETO"] --> B["Phase B (Hybrid Quorum)<br/>5 Bot Arbiters + Human Specialists<br/>Weighted by Had-e-Tasar Capacity<br/>Tier 5 Inspector (36) & Tier 12 Arbitrator (7,896)"]
    B --> C["Phase C (Full DAO Court)<br/>On-Chain / Edge Tribunal in dao-governance<br/>Stake/XP Bonds + Anti-Collusion AI<br/>Veto Appeals + Preview Miss (33%)"]
```

---

## 🛡️ Phase A (Active Now) — 5-Vault Control-Plane Bot Arbitration & Veto Gate
## فاز A (فعال هم‌اکنون) — شورای ۵ داور رباتی کنترل‌پلین با حق وتو

Implemented natively in `task-hub/worker/src/arbitration-council.js`, `ci-actions/.github/workflows/reusable-arbitration-gate.yml`, `ci-actions/scripts/arbitration_quorum_gate.py`, and `github-bale-router/worker.js`:

### 1. Deterministic 5-Arbiter Matrix | ماتریس ۵ داور تخصصی کنترل‌پلین

| Arbiter ID | Control-Plane Vaults | English Mandate | مأموریت فارسی و معیار وتو (`VETO`) |
| :--- | :--- | :--- | :--- |
| `arbiter:task-hub` | `task-hub` | Validates `Task-UID`, strict `Refs`/`Closes WORLD-OF-METARANG/task-hub#<N>` syntax (zero missing `#`), and detects concurrent open-PR file overlaps. | راستی‌آزمایی `Task-UID`، لینک معتبر با `#` به `task-hub` و شناسایی تداخل فایل در PRهای هم‌زمان باز |
| `arbiter:ci-actions` | `ci-actions` | Enforces 40-char Action SHA pinning, bans `secrets: inherit`, blocks deletion of `metarang-core.yml` / security configs, and blocks inline bypasses (`nosemgrep`, `# nosec`, `gitleaks:allow`). | تضمین پین ۴۰ کاراکتری اکشن‌ها، ممنوعیت `secrets: inherit`، حفاظت از فایل‌های امنیتی و منع دورزدن اسکنرها |
| `arbiter:repo-topology-code-graph` | `repo-topology`, `code-graph` | Guards `.proto`, `abis/`, `schema/`, and `topology/` against un-deprecated deletions and requires documented blast-radius/parity verification on contract-plane repos (`shared-contracts`, `blockchain-abi`, `shared-sdk`, `i18n-engine`). | حفاظت از قراردادهای میان‌مخزنی در برابر حذف تعریف‌نشده و الزام ثبت تحلیل شعاع اثر (`blast_radius`) |
| `arbiter:audit-engine` | `audit-engine` | Detects 10-layer stability regression risks: deleted test files, high net test deletions (`>= 40` lines without replacement rationale), and committed `.pyc` / binary artifacts. | پایش رگرسیون پایداری ۱۰ لایه، جلوگیری از حذف تست‌های خودکار و مسدودسازی آرتیفکت‌های باینری |
| `arbiter:executive-specs-docs` | `executive-specs`, `.github` | Protects constitutional `GNU AGPL-3.0` `LICENSE` and enforces monotonic `METARANG-DOC-REV` anti-downgrade timestamps across 7-language READMEs. | حفاظت از منشور لایسنس `AGPL-3.0` و جلوگیری از بازگشت نسخه مستندات (`METARANG-DOC-REV`) |

### 2. Automatic PR Metadata Hygiene & Veto Enforcement | بهداشت متادیتای PR و اعمال وتو
- **Auto-Population on `pull_request` (`opened`, `synchronize`, `reopened`):** Infers and attaches canonical `domain:*`, `target:<repo>`, `tier:*`, `track:open-source`, and `arbitration:approved|veto` labels + auto-assigns the PR author if unassigned so Bale PR cards never show `بدون برچسب` or `مسئولان: تعیین نشده`.
- **Single-Arbiter Veto Semantics:** If **ANY** of the 5 arbiters votes `VETO`:
  1. Publishes GitHub Check Run **`governance-arbitration-quorum`** with `conclusion: "failure"`.
  2. On human-authored PRs, `world-of-metarang-governance-app[bot]` submits a formal **`REQUEST_CHANGES`** review containing `<!-- METARANG-ARBITRATION-VETO -->` and the full 5-arbiter vote table.
  3. Dispatches a dedicated Bale VETO alert card (`BaleRouterRPC.notifyArbitrationVerdict` + webhook fallback) to the repository's working group and Central Main PRs channel (`6245759076`).
- **Unanimous 5/5 Clearance:** When all 5 arbiters vote `APPROVE` (`0` vetoes), `governance-arbitration-quorum` completes with `success` and `world-of-metarang-governance-app[bot]` submits a formal **`APPROVE`** review on human-authored PRs.
- **Bale PR Card Transparency:** `👀 داوران (Reviewers):` in `github-bale-router/worker.js` always renders assigned human reviewers alongside `🤖 شورای داوری حاکمیتی (5 داور کنترل‌پلین)` and its live quorum/veto verdict badge.

---

## 🤝 Phase B (Hybrid Quorum) — Control-Plane Bots + Had-e-Tasar Human Specialists
## فاز B (اجماع ترکیبی) — هم‌افزایی داوران رباتی با متخصصان انسانی تحت وزن «حد تأثیر»

Phase B fuses deterministic Phase A bot checks with meritocratic human specialist review weighted by **`Had-e-Tasar` (Threshold of Influence)** from `dao-governance/workers/index.ts` (`GOVERNANCE_TIERS`) and `core-algorithms/03-governance-had-e-tasar`:

### 1. 13-Tier Had-e-Tasar Intrinsic Capacity Alignment | هم‌ترازی ظرفیت ذاتی ۱۳ سطح حاکمیتی

| Governance Role (FA / EN) | Tier | Intrinsic Capacity ($C_i$) | Phase B Arbitration Authority |
| :--- | :---: | :---: | :--- |
| توسعه‌دهنده / Developer | Tier 4 | `18` | Domain PR implementation & peer review advisory vote |
| بازرس / Inspector | Tier 5 | `36` | Mandatory technical sign-off for Tier-2 domain PRs & test-coverage audits |
| دادخواه / Advocate | Tier 7 | `166` | Privacy, SSO/Identity (`sso-core`) & contributor dispute mediation |
| کارگزار / Commissioner | Tier 11 | `3,696` | Financial smart contracts (`token-psc`, `token-psd`, `defi-uniswap-liquidity`) sign-off |
| داور / Arbitrator | Tier 12 | `7,896` | Override review of contested Phase A soft-vetoes & structural conflict rulings |
| دادگذار / Legislator | Tier 13 | `16,369` | Constitutional charter (`executive-specs`, `.github`, `ci-actions` Zero-Override policy) ratification |

### 2. Hybrid Quorum Formula | فرمول اجماع ترکیبی فاز B
- **Hard Safety Invariants (Non-Overridable by Humans):** `arbiter:ci-actions` (secrets/SHA pinning/Zero-Override) and `arbiter:executive-specs-docs` (`LICENSE` removal) remain **strictly non-overridable** even in Phase B.
- **Weighted Human + Bot Quorum Score ($Q_{\text{hybrid}}$):** For architectural/domain PRs where bots pass (`5/5`) or raise a contestable soft-flag (e.g., justified major refactor), human reviewers cast signed votes weighted by their effective Had-e-Tasar impact ($I_{\text{eff}}$ after Progressive Burn & Impact Decay from `dao-governance/workers/index.ts`):

$$Q_{\text{hybrid}} = w_{\text{bot}} \cdot S_{\text{council}} + w_{\text{human}} \cdot \frac{\sum_{j \in \mathcal{R}^{+}} I_{\text{eff}}(j) - \sum_{k \in \mathcal{R}^{-}} I_{\text{eff}}(k)}{\Theta_{\text{tier}}}$$

Where $\Theta_{\text{tier}}$ is the criticality threshold for the target repository tier (`Tier-0-Constitutional`, `Tier-1-Mission-Critical`, `Tier-2-Core-Domain`), and any verified `Citizen-ID` specialist's vote is recorded immutably in `task-hub/ledger/accountability-log.json` and `dao-governance` Durable Objects (`IMPACT_ENGINE_DO`).

### 3. Integration Deliverables for Phase B
1. Formalize fixed-point / `BigInt` Had-e-Tasar equations (`0` IEEE-754 drift) in `core-algorithms/03-governance-had-e-tasar/README.md` (resolving forensic finding `SEC-CA-02`).
2. Sync `shared-contracts` schema `governance/arbitration-verdict.v1.json` between `task-hub`, `dao-governance`, and `github-bale-router`.
3. Map `task-hub` international XP tiers (`Senior` / `Principal` / `Distinguished` / `Sovereign`) to minimum Had-e-Tasar eligibility proofs via `sso-core` (`Time-Tunnel SSO` JWT + `Citizen-ID`).

---

## 🏛️ Phase C (Full On-Chain / Edge DAO Arbitration Court) — `dao-governance` & `HadETasarEngine.sol`
## فاز C (دادگاه کامل داوری دائو) — حل اختلاف روی زنجیره/لبه، ضدتبانی و پیوند با `Preview Miss (33%)`

Phase C transitions contested vetoes, cross-repo architectural disputes, and accountability slashes into a transparent, Sybil-resistant **DAO Arbitration Court** spanning Arbitrum One smart contracts (`HadETasarEngine.sol` + `token-psc`) and Cloudflare Edge Durable Objects (`dao-governance/workers/index.ts`):

### 1. Dispute Resolution & Veto Appeal Tribunal | دادگاه تجدیدنظر وتو و حل اختلاف
1. **Appeal Bond (Stake / XP Escrow):** A contributor contesting a Phase A/B `VETO` stakes a bounded portion of intrinsic Had-e-Tasar capacity (or PSC bond) via `HadETasarEngine.sol` (`appealVeto(bytes32 prHash, bytes32 checkRunDigest)`).
2. **Randomized Domain Jury Selection:** Selects a 5- or 7-seat panel from eligible `Tier 5 Inspector` (`36`) and `Tier 12 Arbitrator` (`7,896`) citizens with **zero prior co-commit / collusion graph affinity** (verified via `code-graph` + `audit-engine` co-authorship graphs).
3. **Deterministic Settlement & Progressive Lock Penalty:**
   - **Appeal Upheld:** Bond unlocked (`24h`), PR cleared with cryptographic `delegation_receipt_version: 3.0.0`, and bot rule false-positive logged as a remediation issue in `ci-actions`/`task-hub`.
   - **VETO Upheld:** Bond enters exponential `Progressive Lock Penalty` (matching `dao-governance/workers/index.ts` `consecutiveFailures` lock curve) and accountability ledger records the incident.

### 2. Anti-Collusion, Sybil Resistance & ZKP Whistleblowing | مقاومت در برابر تبانی و سیبیل
- **Collusion Risk Score ($R_{\text{collusion}} \in [0, 1]$):** Aggregates temporal vote clustering, IP/ASN hash overlap, reciprocal approval rings across PRs, and wallet funding-graph proximity. Any tribunal with $R_{\text{collusion}} > \tau_{\text{max}}$ auto-freezes into `FLAGGED_COLLUSION` for `Tier 12 Arbitrator` + `Tier 13 Legislator` audit.
- **ZKP Whistleblower Flags (`zkpWhistleblowerFlags`):** Allows anonymous cryptographic proof of reviewer bribery or hidden backdoor collusion without exposing the whistleblower's `Citizen-ID`.
- **Anti-Whale Progressive Burn:** Higher-tier citizens intervening in lower-tier repo disputes incur deterministic impact burn so a single whale cannot capture localized repo arbitration.

### 3. `Preview Miss (33%)` Integration | یکپارچه‌سازی شاخص خطای پیش‌نمایش (`Preview Miss 33%`)
- **Definition:** In `WORLD-OF-METARANG`, **`Preview Miss (33%)`** tracks when a merged PR passes static checks/reviewers yet degrades live preview, runtime health, visual/3D WebGL parity, or 7-language schema/SEO beacons post-merge — attributing a **33% accountability penalty weight** to approving reviewers/arbiters alongside the author!
- **Phase C Feedback Loop:**
  1. Post-merge synthetic monitors (`web-nextjs` Lighthouse/Schema beacons, `world-3d-client` WebGL preview capture, `audit-engine` 10-layer drift probe) emit a signed `PREVIEW_MISS` telemetry event if a merged PR causes regression within the observation window (e.g., `24h` / `72h`).
  2. `task-hub` + `dao-governance` automatically deduct **33%** of the review-credit / arbiter reputation slice from every human (or DAO juror) who voted `APPROVE` on the regressing commit, while flagging the corresponding bot arbiter heuristic for immediate test-case reinforcement!
  3. High-accuracy arbiters who cast a **preventative `VETO`** confirmed by post-hoc fault injection earn a **Preventative Guardian Bonus** from the `50% Advisors PSC Pool` (`DELEGATION_CHARTER.md`).

---

## 🧭 Chief Architect Decision Questionnaire (For Deep DAO Phase Analysis)
## پرسشنامه تصمیم‌گیری معماری برای جلسه تحلیل عمیق فاز دائو (با معمار ارشد)

Before locking the Solidity ABI (`HadETasarEngine.sol`) and Phase B/C Cloudflare Durable Object schemas, please review and ratify the following **8 architectural decision points**:

| # | Decision Domain / محور تصمیم | Key Architectural Question (EN) | پرسش کلیدی معماری (FA) | Candidate Options / گزینه‌های پیشنهادی |
| :-: | :--- | :--- | :--- | :--- |
| **Q1** | **Hard vs. Soft Veto Boundary** | Which of the 5 Phase A bot arbiters should remain **permanently non-overridable** even by a Tier 12/13 DAO tribunal? | کدام‌یک از ۵ داور رباتی فاز A باید حتی در برابر رأی دادگاه دائوی سطح ۱۲/۱۳ **غیرقابل نقض (Non-Overridable)** باقی بمانند؟ | `(A)` Only `arbiter:ci-actions` (secrets/SHA) & `LICENSE` <br>`(B)` All 3 security/contract/stability arbiters (`ci-actions`, `repo-topology`, `audit-engine`) <br>`(C)` All 5 unless Tier 13 constitutional amendment passes |
| **Q2** | **Hybrid Weight Split ($w_{\text{bot}} : w_{\text{human}}$)** | In Phase B, how should approval authority split between the 5-Vault Bot Council and Had-e-Tasar human specialists? | در فاز B وزن تصمیم‌گیری بین شورای ۵ داور رباتی و متخصصان انسانی حد تأثیر چگونه تقسیم شود؟ | `(A)` Mandatory Bot Gate (`5/5` prerequisite) + Human Quorum for Tier-0/1 repos <br>`(B)` Weighted `50% / 50%` composite score <br>`(C)` Repo-tier adaptive (`Tier-0`: 100% Bot + 2 Humans, `Tier-2`: 100% Bot + 1 Human) |
| **Q3** | **`Preview Miss (33%)` Attribution Window & Split** | What post-merge observation window triggers `Preview Miss (33%)`, and how is the 33% penalty split across multiple approving reviewers? | پنجره پایش پس از مرج برای فعال‌سازی `Preview Miss (33%)` چقدر باشد و جریمه ۳۳٪ بین چند داور تأییدکننده چگونه توزیع شود؟ | `(A)` `24h` window, proportional to each reviewer's Had-e-Tasar weight <br>`(B)` `72h` window, equal split across all `APPROVE` signers <br>`(C)` `7d` window for Tier-0/1 repos + `24h` for Tier-2 repos |
| **Q4** | **Veto Appeal Bond Denomination** | Should Veto Appeal bonds in Phase C lock **intrinsic Had-e-Tasar capacity only**, **PSC tokens**, or **dual XP + PSC**? | وثیقه ثبت تجدیدنظر وتو در فاز C از کدام منبع قفل شود؟ | `(A)` Intrinsic Had-e-Tasar capacity only (Sybil-proof, zero pay-to-win) <br>`(B)` Dual Intrinsic Capacity + PSC micro-bond <br>`(C)` Earned `task-hub` Verified XP + Intrinsic Capacity |
| **Q5** | **Jury Size & Selection Entropy** | What panel size and verifiable randomness source should select Phase C dispute jurors? | تعداد اعضای هیئت منصفه فاز C و منبع تصادفی‌سازی غیرقابل دستکاری آن چه باشد؟ | `(A)` 5 jurors via Arbitrum VRF / commit-reveal <br>`(B)` 7 jurors (5 Tier-5 Inspectors + 2 Tier-12 Arbitrators) <br>`(C)` Tier-scaled (3 / 5 / 9 jurors by `blast_radius`) |
| **Q6** | **Collusion Threshold ($\tau_{\text{max}}$)** | At what `collusionRiskScore` should a PR arbitration vote auto-freeze and escalate to `Tier 12 Arbitrator`? | در چه آستانه‌ای از `collusionRiskScore` رأی‌گیری داوری به‌صورت خودکار متوقف و به داور سطح ۱۲ ارجاع شود؟ | `(A)` Strict `>= 0.25` <br>`(B)` Balanced `>= 0.40` (with warning at `0.25`) <br>`(C)` Tier-dependent (`0.20` for Tier-0, `0.45` for Tier-2) |
| **Q7** | **On-Chain vs. Edge Settlement Cadence** | Should every PR arbitration receipt settle directly on Arbitrum One, or batch-anchor Merkle roots from `dao-governance` Durable Objects? | آیا هر رسید داوری PR مستقیماً روی Arbitrum One ثبت شود یا به‌صورت دوره‌ای با درخت مرکل از Cloudflare Durable Objects لنگراندازی شود؟ | `(A)` Hourly/Daily Merkle root anchoring on Arbitrum One + instant Edge execution (lowest gas, 100M+ scale) <br>`(B)` Direct on-chain tx for Tier-0/1 + Merkle batch for Tier-2 |
| **Q8** | **Emergency Constitutional Pause** | During a live zero-day supply-chain incident, who holds break-glass pause authority while keeping full public auditability? | در شرایط اضطراری حمله روز صفر (Zero-Day)، چه مکانیزمی حق توقف فوری مرج کل سازمان را با ثبت کامل ممیزی دارد؟ | `(A)` Multisig (`Tier 13 Legislator` + `@hosseinqadiri` Guardian) with 48h auto-expiry <br>`(B)` Automated `audit-engine` circuit-breaker requiring 2/3 Tier-12 Arbitrators to lift |

---

*Prepared for review and ratification inside `WORLD-OF-METARANG/task-hub#115` (`MR-ARBITRATION-GATE-AND-MEDIA-FIX-01`).*
