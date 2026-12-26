/**
 * WORLD-OF-METARANG Control-Plane 5-Vault Governance Bot Arbitration Council & Veto Engine
 * + Deterministic TH-04 Priority-Lease Queue + Post-Merge Auto-Unblock + Cross-Repo Consumer Arbiters
 * Task-UID: MR-ARBITRATION-GATE-AND-MEDIA-FIX-01 / MR-ARB-CHRONOLOGICAL-BILINGUAL-01 / MR-STAGE1-CROSSREPO-ARBITER-TH04-AND-DOSSIER-LINKS
 *
 * Executes on pull_request (opened, synchronize, reopened) & pull_request.closed:
 *   1. Auto-populates canonical PR taxonomy labels & assigns PR author if unassigned.
 *   2. Evaluates 5 specialized control-plane arbiters + dynamic downstream consumer arbiters:
 *        - arbiter:task-hub                 (Task-UID scope with Dependabot MR-MAINT-DEPS auto-bind,
 *                                            Refs/Closes #N linkage, TH-04 deterministic Priority-Lease)
 *        - arbiter:ci-actions               (workflow/action SHA pinning, secret hygiene, Zero-Override non-bypass)
 *        - arbiter:repo-topology-code-graph (cross-repo contract parity, structural deletions, blast-radius safety)
 *        - arbiter:audit-engine             (10-layer stability regression & test/guard deletion check)
 *        - arbiter:executive-specs-docs     (architectural charter compliance & monotonic METARANG-DOC-REV)
 *        - arbiter:consumer:<repo>          (downstream Next.js/React/Unity/client API & contract compatibility
 *                                            + idempotent [MR-SYNC-...] auto-issue + LOCKSTEP_READY gate)
 *   3. Publishes deterministic GitHub Check Run `governance-arbitration-quorum`.
 *   4. Preserves the multi-bot, append-only chronological PR timeline (NO bot consolidation, NO in-place comment PATCH):
 *        - Strictly deduplicates webhook redeliveries ONLY on `(repo, pr_number, head_sha, evaluation_kind)`.
 *        - Every new commit SHA (or post-unblock re-evaluation) appends a fresh timestamped Bilingual (FA + EN)
 *          report box at the bottom of the PR timeline without ever editing earlier boxes (`0` comment PATCH calls).
 */

import { mapRepoToDomain, getLabelStyle } from "./taxonomy-labels.js";
import {
  evaluateCrossRepoConsumerArbiters,
  fetchCompanionPrStatuses,
  ensureCompanionSyncIssues,
  mergeTopologyEdgesIntoGraph,
} from "./cross-repo-consumer-arbiter.js";
import {
  evaluateAlgorithmImpact,
  formatAlgorithmImpactNoticeMarkdown,
  fetchAlgorithmRegistryCached,
} from "./algorithm-drift-monitor.js";
import {
  CENTRAL_SECURITY_CHANNEL_ID,
  scanPrFilesForPrivilegeEscalation,
  buildPriv04SecurityAlertCard,
} from "./privilege-escalation-guard.js";
import {
  computeArbitrationDigest,
  formatArbitrationDigestMarker,
  shouldSuppressDuplicateArbitrationPost,
} from "./arbitration-comment-dedup.js";
import {
  ARBITRATION_LABEL as DATA_ARBITRATION_LABEL,
  HOLD_STATUS as DATA_HOLD_STATUS,
  scanDataSovereigntyPrFiles,
  buildDataImpactManifest,
  renderDataImpactMarkdown,
  buildDataSovereigntyAlertCard,
} from "./data-sovereignty-guard.js";
import { evaluateAutonomyGuard } from "./autonomy-identity-guard.js";
import { extractTaskUid as extractLinkageTaskUid, fetchLinkedStagingContext } from "./stage-qa-linkage.js";

export const ARBITRATION_CHECK_NAME = "governance-arbitration-quorum";
export const DEFAULT_EVALUATION_KIND = "arbitration-quorum";

export const ARBITER_DEFINITIONS = Object.freeze([
  {
    id: "arbiter:task-hub",
    domain: "Task-UID Scope, Linkage & Concurrent Overlap",
    domainFa: "هم‌ترازی Task-UID، ارجاع ایشو و صف اولویت‌دار TH-04",
  },
  {
    id: "arbiter:ci-actions",
    domain: "Workflow Integrity, SHA Pinning & Zero-Override",
    domainFa: "سلامت ورک‌فلو، پین SHA چهل‌کاراکتری و سیاست Zero-Override",
  },
  {
    id: "arbiter:repo-topology-code-graph",
    domain: "Cross-Repo Contract Parity & Blast Radius",
    domainFa: "تطابق قراردادهای میان‌مخزنی و ایمنی شعاع انفجار",
  },
  {
    id: "arbiter:audit-engine",
    domain: "10-Layer Stability Regression & Test Guard",
    domainFa: "گارد رگرسیون پایداری ۱۰ لایه و الزام تست خودکار",
  },
  {
    id: "arbiter:executive-specs-docs",
    domain: "Constitutional Charter & Monotonic Doc-Rev",
    domainFa: "منشور حاکمیتی و یکنواختی صعودی METARANG-DOC-REV",
  },
]);

const TASK_UID_RE = /\b(?:EP|MR)-[A-Z0-9-]+\b/gi;
const VALID_LINK_RE = /(?:Closes|Fixes|Resolves|Refs)\s+\[?(?:(?:WORLD-OF-METARANG\/)?([a-z0-9._-]+))?#(\d+)\]?/i;
const MISSING_HASH_RE = /(?:Closes|Fixes|Resolves|Refs)\s+(?:WORLD-OF-METARANG\/)?task-hub(\d+)\b/i;
const DOC_REV_RE = /<!--\s*METARANG-DOC-REV:\s*([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z)\s*\|\s*([A-Za-z0-9._-]+)\s*-->/;
const SECURITY_GUARD_PATH_RE = /^(?:\.github\/workflows\/metarang-core\.yml|configs\/gate-status\.json|configs\/semgrep-custom-rules\.yml|configs\/gitleaks\.toml)$/;
const TEST_FILE_RE = /^(?!.*(?:^|\/)__pycache__\/)(?!.*\.py[co]$).*(?:(?:^|\/)(?:__tests__|tests?)\/|(?:^|\/)(?:test_|spec_)|(?:^|\/)(?:tests?|specs?)\.[a-z0-9]+$|(?:[._-](?:tests?|specs?)\.)|(?:(?:Test|Tests|Spec|Specs)\.[a-z0-9]+$)|(?:\.t\.sol$))/i;
const RUNTIME_CODE_RE = /\.(?:js|mjs|cjs|ts|tsx|py|go|php|sol|cs)$/i;
const BUGFIX_BRANCH_RE = /^(?:fix|bugfix|hotfix)\//i;
const BUGFIX_TITLE_RE = /^fix(?:\([^)]*\))?!?:/i;
const STAGING_PROMOTE_RE = /^promote\s+staging\s+to\s+main\b/i;
const PROMOTE_HEAD_BRANCH_RE = /^promote\/[A-Za-z0-9._-]+$/i;
const STAGE_K6_EVIDENCE_RE = /<!--\s*METARANG-STAGE-K6-EVIDENCE\s+(\{[\s\S]*?\})\s*-->/g;
const CRITICAL_CONTRACT_REPOS = new Set(["shared-contracts", "blockchain-abi", "shared-sdk", "i18n-engine"]);
const ARBITRATION_BOX_MARKER_PREFIX = "<!-- METARANG-ARBITRATION-BOX ";
const ARBITRATION_BOX_MARKER_RE = /<!--\s*METARANG-ARBITRATION-BOX\s+(\{[^\n\r]*?\})\s*-->/g;

const MAX_SEEN_RETRY_KEYS = 500;
const SEEN_ARBITRATION_DELIVERIES = new Set();

const BYPASS_PATTERNS = [
  { label: "nosemgrep", re: /\bnosemgrep\b/i },
  { label: "# nosec", re: /#\s*nosec\b/i },
  { label: "gitleaks:allow", re: /\bgitleaks:allow\b/i },
  { label: "secrets: inherit", re: /secrets\s*:\s*inherit\b/i },
  { label: "--no-verify", re: /--no-verify\b/i },
];

const ARBITRATION_LABEL_STYLES = Object.freeze({
  "arbitration:approved": { color: "16A34A", description: "Control-Plane & Consumer Arbitration Quorum Approved" },
  "arbitration:veto": { color: "DC2626", description: "Blocked by Control-Plane or Consumer Arbiter VETO" },
});

const TRUSTED_K6_EVIDENCE_AUTHORS = new Set([
  "github-actions[bot]",
  "world-of-metarang-governance-app[bot]",
]);
const TRUSTED_AUTOMERGE_ACTORS = new Set([
  "world-of-metarang-governance-app[bot]",
  "github-actions[bot]",
]);
const DEPENDABOT_USER_ID = 49699333;
const DEPENDABOT_ALLOWED_FILE_RE =
  /^(?:.+\/)?(?:package\.json|package-lock\.json|yarn\.lock|pnpm-lock\.yaml|npm-shrinkwrap\.json|go\.mod|go\.sum|composer\.json|composer\.lock|requirements(?:[-_.a-zA-Z0-9]+)?\.txt|pyproject\.toml|poetry\.lock|Pipfile(?:\.lock)?|uv\.lock|Cargo\.toml|Cargo\.lock|Gemfile(?:\.lock)?|foundry\.toml|remappings\.txt|\.gitmodules|Dockerfile(?:[-_.a-zA-Z0-9]+)?|docker-compose(?:[-_.a-zA-Z0-9]+)?\.ya?ml)$|^\.github\/workflows\/[A-Za-z0-9._-]+\.ya?ml$/;

const AUTH_CONTEXT_PATH_RE = /(?:auth|login|logout|oauth|sso|session|token|cookie|redirect|rbac|citizen|permission|guard|middleware)/i;
const AUTH_CONTEXT_CONTENT_RE = /(?:auth|login|oauth|sso|session|Bearer|setCookie|redirect_to|back_url|OAuthFrontendURL|citizen_?id|HM-\d{4,10})/i;
const REDIRECT_VAR_PART = "(?:destination|dest|redirect_?to|redirectTo|redirectUri|redirect_uri|back_?url|backURL|backUrl|return_?url|returnUrl|callback_?url|callbackUrl)";
const CONFIGURED_ORIGIN_PART = "(?:configured|frontEndURL|frontendURL|frontendUrl|allowedOrigin|allowed_origin|baseURL|baseUrl|appURL|appUrl|publicURL|publicUrl|expectedOrigin|origin)";
const AUTH_REDIRECT_EXACT_PATTERNS = [
  new RegExp(`\\b${REDIRECT_VAR_PART}\\b\\s*(?:===?|!==?)\\s*\\b${CONFIGURED_ORIGIN_PART}\\b`, "i"),
  new RegExp(`\\b${CONFIGURED_ORIGIN_PART}\\b\\s*(?:===?|!==?)\\s*\\b${REDIRECT_VAR_PART}\\b`, "i"),
];
const AUTH_REDIRECT_SAFE_RE = /(?:url\.Parse\s*\(\s*(?:destination|dest|redirect|back)|new\s+URL\s*\(|\.Hostname\s*\(\s*\)|\.Host\b|\.origin\b|strings\.EqualFold|allowedOrigins|allowlist)/i;
const AUTH_COOKIE_NAME_PART = "(?:auth|token|access_token|refresh_token|session|sso|jwt|metarang_auth|hm_session)";
const AUTH_COOKIE_SET_RE = new RegExp(`\\b(?:setCookie|Cookies\\.set)\\s*\\(\\s*["']${AUTH_COOKIE_NAME_PART}["']\\s*,([^;\\n]+)\\)`, "i");
const AUTH_DOC_COOKIE_RE = new RegExp(`document\\.cookie\\s*=\\s*([\`"'a-zA-Z0-9_$.+{}:=;/&%\\-\\s]+?${AUTH_COOKIE_NAME_PART}\\s*=[^;\\n]+)`, "i");
const GO_HTTP_COOKIE_RE = new RegExp(`http\\.Cookie\\s*\\{([^}]*Name\\s*:\\s*["']${AUTH_COOKIE_NAME_PART}["'][^}]*)\\}`, "gi");
const PHP_SETCOOKIE_RE = new RegExp(`\\bsetcookie\\s*\\(\\s*["']${AUTH_COOKIE_NAME_PART}["']\\s*,([^;\\n]+)\\)`, "i");
const AUTH_SILENT_CATCH_RE = /\bcatch\s*(?:\([^)]*\))?\s*\{([^{}]*)\}/g;
const AUTH_TRY_OP_RE = /(?:\/api\/auth\b|\/oauth\b|\/sso\b|\blogin\b|\blogout\b|\bsignIn\b|\bsignOut\b|\bsetCookie\b|document\.cookie\b|Cookies\.set\b|Cookies\.remove\b|\bAuthorization\b|\bBearer\b|\brefreshToken\b|\baccessToken\b|\bauthToken\b|\bverifyJwt\b|\bverifyToken\b|\bintrospect\b|\bauthenticate\b|\bauthorize\b|\bgetSession\b|\bsessionToken\b|\boauthCallback\b|\bredirect_to\b|\bback_url\b)/i;
const INFRA_CACHE_TRY_RE = /(?:caches\.default|\bedgeCache\b|\bephemeralCache(?:Get|Put|Delete)\b|\bbuildEphemeralCacheRequest\b|\bREPO_REGISTRY_KV\b|\bkv\.(?:get|put|delete)\b|\bcache\.(?:match|put|delete)\b|\bbale_recent_receipts\b|\bbale_disc_delivered\b)/i;
const AUTH_HM_CASE_RE = /(?:["']HM-(?!0{4,10}["'])\d{4,10}["']\s*(?:===?|!==?)\s*[^\n;)]+|[^\n;(]+\s*(?:===?|!==?)\s*["']HM-(?!0{4,10}["'])\d{4,10}["'])/i;
const CITIZEN_ID_VAR_PART = "(?:citizen_?id|citizenId|citizenCode|citizen_code|hm_?code|hmCode|hm_?id|hmId)";
const AUTH_CITIZEN_VAR_CASE_RE = new RegExp(`(?:^|[^\\w.])([^\\n;()]*\\b${CITIZEN_ID_VAR_PART}\\b[^\\n;()]*\\s*(?:===?|!==?)\\s*[^\\n;()]+)`, "i");
const AUTH_CITIZEN_LIST_INCLUDES_RE = new RegExp(`\\.(?:includes|indexOf)\\s*\\(\\s*[^)]*\\b${CITIZEN_ID_VAR_PART}\\b[^)]*\\)`, "i");
const AUTH_CASE_FOLD_RE = /(?:toLowerCase|toUpperCase|EqualFold|strings\.ToLower|strings\.ToUpper|strtolower|strtoupper|strcasecmp|\.lower\s*\(|\.upper\s*\(|\.casefold\s*\(|normalizeCitizenId|canonicalCitizenId|regexp\.|re\.IGNORECASE|\/i\b)/i;
const AUTH_EMPTY_CMP_RE = /(?:===?|!==?)\s*(?:""|''|null|undefined|nil|None|false|true|0)\b|\b(?:""|''|null|undefined|nil|None)\s*(?:===?|!==?)/i;

const GS_MAX_LOC = 140;
const NEW_OPERATIONAL_SCRIPT_MAX_LOC = 300;
const OPERATIONAL_SCRIPT_RE = /^scripts\/.*\.(?:py|js|mjs|cjs|sh|gs)$/i;
const HARDCODED_REPO_COUNT_RE = /(?:\b(?:39|40|41)\s+repositor(?:y|ies)\b|\b(?:TOTAL_REPOS|REPO_COUNT|ACTIVE_REPOS)\s*=\s*(?:39|40|41)\b)/i;
const HARDCODED_SHEET_HEADERS_RE = /\b(?:const|let|var)\s+[A-Z0-9_]*HEADERS\s*=\s*\[/;
const GS_TAB_SYNC_FN_RE = /^\s*function\s+sync[A-Z][A-Za-z0-9_]*\s*\(/gm;
const SHEETS_SIMULATOR_TEST_RE = /(?:sheets[-_]?modules[-_]?simulator|spreadsheetapp[-_]?sim).*\.(?:test\.)?m?js$/i;
const STATIC_REPO_SLUG_ARRAY_RE = /\[\s*(?:["'](?:WORLD-OF-METARANG\/)?(?:web-nextjs|app-reactjs|sso-web|sso-core|core-microservices|task-hub|ci-actions|audit-engine|executive-specs|github-bale-router|multiverse-foundation|shared-sdk|shared-contracts)["']\s*,\s*){5,}/i;
const AE_MOD_EXEMPT_NAMES = new Set([
  "arbitration_quorum_gate.py",
  "arbitration-council.js",
  "modular_anti_hardcode_auditor.py",
  "cross_repo_contract_arbiter.py",
  "deterministic_spec_auditor.py",
]);

export function evaluateAeModRules(files = [], { isBot = false, sheetsSimulatorPassed = undefined } = {}) {
  const findings = [];
  const list = Array.isArray(files) ? files : [];
  const activePaths = list.filter((f) => String(f?.status || "") !== "removed").map((f) => String(f?.filename || ""));
  const touchesGsOrContract = activePaths.some(
    (p) => p.toLowerCase().endsWith(".gs") || p.toLowerCase().endsWith("master-sheet-contract.json")
  );
  const touchesSimTest = activePaths.some((p) => SHEETS_SIMULATOR_TEST_RE.test(p));

  for (const f of list) {
    const fname = String(f?.filename || "");
    const status = String(f?.status || "");
    if (!fname || status === "removed") continue;
    const low = fname.toLowerCase();
    const base = fname.split("/").pop() || fname;
    const isNonCode =
      /\.(?:md|txt|json|yml|yaml|toml|lock)$/i.test(low) ||
      /^(?:schema|ledger|docs|catalog|audits)\//i.test(low) ||
      TEST_FILE_RE.test(fname) ||
      AE_MOD_EXEMPT_NAMES.has(base);
    const addedLines = extractAddedLines(f?.patch || "");
    const scanText = f?.content !== undefined ? String(f.content) : addedLines.join("\n");
    const loc =
      f?.content !== undefined
        ? String(f.content).split(/\r?\n/).length
        : f?.line_count !== undefined
          ? Number(f.line_count)
          : Number(f?.additions || addedLines.length);

    if (low.endsWith(".gs") && loc > GS_MAX_LOC) {
      findings.push({
        ruleCode: "AE-MOD-01",
        evidence: `\`${fname}\` (${loc} LOC > ${GS_MAX_LOC})`,
        reasonEn: `AE-MOD-01: Apps Script module \`${fname}\` has ${loc} LOC (exceeds \`<= ${GS_MAX_LOC}\` LOC ceiling).`,
        reasonFa: `قاعده AE-MOD-01: ماژول Apps Script \`${fname}\` دارای ${loc} خط است (سقف مجاز حداکثر ${GS_MAX_LOC} خط).`,
        remediationEn: `Split \`${fname}\` into single-responsibility micro-modules under \`scripts/sheets-modules/\` with \`<= ${GS_MAX_LOC}\` LOC each.`,
        remediationFa: `فایل \`${fname}\` را به زیرماژول‌های تک‌مسئولیتی با حداکثر ${GS_MAX_LOC} خط تفکیک کنید.`,
      });
    } else if (
      status === "added" &&
      OPERATIONAL_SCRIPT_RE.test(fname) &&
      !isNonCode &&
      !low.endsWith(".gs") &&
      loc > NEW_OPERATIONAL_SCRIPT_MAX_LOC
    ) {
      findings.push({
        ruleCode: "AE-MOD-01",
        evidence: `\`${fname}\` (${loc} LOC > ${NEW_OPERATIONAL_SCRIPT_MAX_LOC})`,
        reasonEn: `AE-MOD-01: New operational script \`${fname}\` has ${loc} LOC (exceeds \`<= ${NEW_OPERATIONAL_SCRIPT_MAX_LOC}\` LOC ceiling).`,
        reasonFa: `قاعده AE-MOD-01: اسکریپت عملیاتی جدید \`${fname}\` دارای ${loc} خط است (سقف مجاز حداکثر ${NEW_OPERATIONAL_SCRIPT_MAX_LOC} خط).`,
        remediationEn: `Decompose \`${fname}\` into clean helper modules each \`<= ${NEW_OPERATIONAL_SCRIPT_MAX_LOC}\` LOC.`,
        remediationFa: `اسکریپت \`${fname}\` را به ماژول‌های کمکی تک‌مسئولیتی با حداکثر ${NEW_OPERATIONAL_SCRIPT_MAX_LOC} خط تفکیک کنید.`,
      });
    }

    if (isNonCode) continue;

    const hcHits = [];
    if (HARDCODED_REPO_COUNT_RE.test(scanText)) hcHits.push("hardcoded org repository count (39/40/41)");
    if (STATIC_REPO_SLUG_ARRAY_RE.test(scanText)) hcHits.push("static repo-slug array outside schema/");
    if (low.endsWith(".gs") && HARDCODED_SHEET_HEADERS_RE.test(scanText)) hcHits.push("hardcoded sheet column headers inside .gs");
    if (hcHits.length > 0) {
      findings.push({
        ruleCode: "AE-HC-02",
        evidence: `\`${fname}\` (${hcHits.join(", ")})`,
        reasonEn: `AE-HC-02: \`${fname}\` violates anti-hardcode invariant (${hcHits.join("; ")}).`,
        reasonFa: `قاعده AE-HC-02: فایل \`${fname}\` ناقض قانون ضدهاردکد است (${hcHits.join("؛ ")}).`,
        remediationEn: "Resolve repositories dynamically from `schema/repo-registry.json` and sheet column maps from `schema/master-sheet-contract.json`.",
        remediationFa: "فهرست مخازن را از `schema/repo-registry.json` و نگاشت ستون‌های شیت را از `schema/master-sheet-contract.json` بخوانید.",
      });
    }

    if (low.endsWith(".gs")) {
      const syncFns = scanText.match(GS_TAB_SYNC_FN_RE) || [];
      const mixesPlanes =
        scanText.includes("UrlFetchApp.fetch(") &&
        scanText.includes("ScriptApp.newTrigger(") &&
        scanText.includes(".setValues(");
      if (syncFns.length >= 3 || mixesPlanes) {
        findings.push({
          ruleCode: "AE-ISO-03",
          evidence: `\`${fname}\` (${syncFns.length} sync routines)`,
          reasonEn: `AE-ISO-03: \`${fname}\` violates single-responsibility blast-radius isolation.`,
          reasonFa: `قاعده AE-ISO-03: فایل \`${fname}\` اصل ایزوله‌سازی شعاع انفجار و تک‌مسئولیتی را نقض کرده است.`,
          remediationEn: "Isolate contract loading, locks, validation, tab execution, and health orchestration into separate micro-modules.",
          remediationFa: "بارگذاری قرارداد، قفل‌ها، اعتبارسنجی، اجرای تب و ارکستراسیون را در ماژول‌های مجزا ایزوله کنید.",
        });
      }
    }
  }

  if (touchesGsOrContract && !isBot) {
    if (sheetsSimulatorPassed !== true) {
      findings.push({
        ruleCode: "AE-SIM-04",
        evidence: "missing verified Node vm SpreadsheetApp simulator execution pass",
        reasonEn: "AE-SIM-04: PR modifies `.gs` or `master-sheet-contract.json` without a verified Node `vm` `SpreadsheetApp` simulator test execution pass (`sheets_simulator_passed: true`).",
        reasonFa: "قاعده AE-SIM-04: تغییر فایل `.gs` یا قرارداد شیت بدون اجرای تأییدشده تست شبیه‌ساز `SpreadsheetApp` در Node `vm` مجاز نیست.",
        remediationEn: "Update and pass `node --test worker/test/sheets-modules-simulator.test.mjs` in CI/local checks.",
        remediationFa: "تست شبیه‌ساز `worker/test/sheets-modules-simulator.test.mjs` را در CI/محلی اجرا و سبز کنید.",
      });
    }
  }

  return findings;
}

export function isOfficialStagePromotionPr({ baseRef = "", headRef = "", labels = [], stageBranch = "staging" } = {}) {
  const base = String(baseRef || "").trim().toLowerCase();
  const head = String(headRef || "").trim();
  const stage = String(stageBranch || "staging").trim().toLowerCase() || "staging";
  const lblSet = new Set(
    (Array.isArray(labels) ? labels : [...(labels || [])])
      .map((l) => String(typeof l === "string" ? l : l?.name || "").trim().toLowerCase())
      .filter(Boolean)
  );
  if (base !== "main") return false;
  return (
    head.toLowerCase() === stage ||
    PROMOTE_HEAD_BRANCH_RE.test(head) ||
    lblSet.has("promotion:staging-to-main")
  );
}

export function isValidWorkflowRunId(val) {
  if (typeof val === "boolean" || val === null || val === undefined) return false;
  if (typeof val === "number") return Number.isInteger(val) && val > 0;
  const s = String(val).trim();
  return /^\d+$/.test(s) && Number(s) > 0;
}

export function extractStageK6Evidence(prBody = "", prComments = []) {
  // GAP-GOV-003: NEVER accept METARANG-STAGE-K6-EVIDENCE from prBody; ONLY trusted bot comments
  void prBody;
  let latest = null;
  for (const c of Array.isArray(prComments) ? prComments : []) {
    if (!c || typeof c !== "object") continue;
    const commentAuthor = String(c.author || c.user?.login || "").trim().toLowerCase();
    if (!TRUSTED_K6_EVIDENCE_AUTHORS.has(commentAuthor)) continue;
    const text = String(c.body || "");
    STAGE_K6_EVIDENCE_RE.lastIndex = 0;
    let m;
    while ((m = STAGE_K6_EVIDENCE_RE.exec(text)) !== null) {
      try {
        const parsed = JSON.parse(m[1]);
        if (parsed && typeof parsed === "object") latest = parsed;
      } catch (parseErr) {
        console.warn("Invalid METARANG-STAGE-K6-EVIDENCE JSON:", parseErr?.message || parseErr);
      }
    }
  }
  return latest;
}

function shasMatch(actual = "", expected = "") {
  const a = String(actual || "").trim().toLowerCase();
  const b = String(expected || "").trim().toLowerCase();
  if (!a || !b || Math.min(a.length, b.length) < 7) return false;
  return a === b || a.startsWith(b) || b.startsWith(a);
}

function extractPrecedingTryBody(text = "", catchStart = 0) {
  let idx = catchStart - 1;
  while (idx >= 0 && /\s/.test(text[idx])) idx -= 1;
  if (idx < 0 || text[idx] !== "}") return "";
  let depth = 0;
  let openPos = -1;
  for (let pos = idx; pos >= 0; pos -= 1) {
    const ch = text[pos];
    if (ch === "}") depth += 1;
    else if (ch === "{") {
      depth -= 1;
      if (depth === 0) {
        openPos = pos;
        break;
      }
    }
  }
  if (openPos < 0) return "";
  const prefix = text.slice(Math.max(0, openPos - 32), openPos);
  if (!/\btry\s*$/.test(prefix)) return "";
  return text.slice(openPos + 1, idx);
}

function extractReconstructedPatchCode(patch = "") {
  const out = [];
  for (const line of String(patch || "").split(/\r?\n/)) {
    if (line.startsWith("+++") || line.startsWith("---") || line.startsWith("@@")) continue;
    if (line.startsWith("+") || line.startsWith(" ")) out.push(line.slice(1));
  }
  return out.join("\n");
}

export function scanPrFilesForAuthContracts(files = []) {
  const violations = [];
  for (const f of Array.isArray(files) ? files : []) {
    const fname = String(f?.filename || "");
    if (!fname || String(f?.status || "") === "removed") continue;
    if (!RUNTIME_CODE_RE.test(fname) || TEST_FILE_RE.test(fname)) continue;
    if (fname.endsWith("arbitration-council.js") || fname.endsWith("auth_contract_gate.py")) continue;
    const patch = String(f?.patch || "");
    const added = extractAddedLines(patch);
    const content = typeof f?.content === "string" && f.content ? f.content : "";
    const scanText = content || extractReconstructedPatchCode(patch);
    if (!scanText) continue;
    const addedSet = new Set(added.map((l) => l.trim()).filter(Boolean));
    const matchesAdded = (snippet) => {
      if (content && !patch) return true;
      for (const rawLn of String(snippet || "").split(/\r?\n/)) {
        const s = rawLn.trim();
        if (!s) continue;
        for (const a of addedSet) {
          if (s.includes(a) || a.includes(s)) return true;
        }
      }
      return false;
    };

    const isAuthFile = AUTH_CONTEXT_PATH_RE.test(fname);
    const hasAuthContent = AUTH_CONTEXT_CONTENT_RE.test(scanText);
    const lines = scanText.split(/\r?\n/);

    // 1. AUTH-REDIRECT-EXACT (forward & reversed equality)
    if (isAuthFile || hasAuthContent) {
      for (let i = 0; i < lines.length; i += 1) {
        const trimmed = lines[i].trim();
        if (!trimmed || /^(?:\/\/|#|\/\*|\*)/.test(trimmed)) continue;
        if (!AUTH_REDIRECT_EXACT_PATTERNS.some((re) => re.test(trimmed))) continue;
        const windowTxt = lines.slice(Math.max(0, i - 3), Math.min(lines.length, i + 4)).join("\n");
        if (AUTH_REDIRECT_SAFE_RE.test(windowTxt)) continue;
        if (!matchesAdded(trimmed)) continue;
        violations.push({
          ruleId: "AUTH-REDIRECT-EXACT",
          file: fname,
          reasonEn: `\`${fname}\` uses single-origin exact equality on OAuth redirect_to/back_url/destination; parse URL and validate origin allowlist.`,
          reasonFa: `فایل \`${fname}\` از مقایسه دقیق رشته‌ای برای \`redirect_to\`/\`back_url\` استفاده کرده است؛ مبدا (Origin) را با allowlist بررسی کنید.`,
        });
      }
    }

    // 2. AUTH-COOKIE-PATH (JS setCookie/Cookies.set, document.cookie, Go http.Cookie, PHP setcookie)
    for (const rawLn of lines) {
      const trimmed = rawLn.trim();
      if (!trimmed || /^(?:\/\/|#|\/\*|\*)/.test(trimmed)) continue;
      const cookieMatch = trimmed.match(AUTH_COOKIE_SET_RE);
      if (cookieMatch && !/\bpath\s*:\s*["']\/["']/i.test(cookieMatch[1]) && matchesAdded(cookieMatch[0])) {
        violations.push({
          ruleId: "AUTH-COOKIE-PATH",
          file: fname,
          reasonEn: `\`${fname}\` writes auth cookie without root \`path: "/"\`.`,
          reasonFa: `فایل \`${fname}\` کوکی احراز هویت را بدون مسیر ریشه \`path: "/"\` ثبت کرده است.`,
        });
      }
      const docCookieMatch = trimmed.match(AUTH_DOC_COOKIE_RE);
      if (docCookieMatch && !/\bpath\s*=\s*\/(?:\s|;|["'`]|$)/i.test(docCookieMatch[1]) && matchesAdded(docCookieMatch[0])) {
        violations.push({
          ruleId: "AUTH-COOKIE-PATH",
          file: fname,
          reasonEn: `\`${fname}\` writes auth cookie via \`document.cookie\` without \`path=/\`.`,
          reasonFa: `فایل \`${fname}\` کوکی احراز هویت را بدون \`path=/\` در \`document.cookie\` نوشته است.`,
        });
      }
      const phpCookieMatch = trimmed.match(PHP_SETCOOKIE_RE);
      if (phpCookieMatch && !/["']\/["']/.test(phpCookieMatch[1]) && matchesAdded(phpCookieMatch[0])) {
        violations.push({
          ruleId: "AUTH-COOKIE-PATH",
          file: fname,
          reasonEn: `\`${fname}\` PHP \`setcookie\` auth cookie call is missing explicit root path \`"/"\`.`,
          reasonFa: `فایل \`${fname}\` در فراخوانی \`setcookie\` PHP مسیر ریشه \`"/"\` را تنظیم نکرده است.`,
        });
      }
    }
    GO_HTTP_COOKIE_RE.lastIndex = 0;
    let goMatch;
    while ((goMatch = GO_HTTP_COOKIE_RE.exec(scanText)) !== null) {
      if (!/\bPath\s*:\s*["']\/["']/.test(goMatch[1]) && matchesAdded(goMatch[0])) {
        violations.push({
          ruleId: "AUTH-COOKIE-PATH",
          file: fname,
          reasonEn: `\`${fname}\` Go \`http.Cookie\` auth cookie struct is missing explicit root \`Path: "/"\`.`,
          reasonFa: `فایل \`${fname}\` در ساختار \`http.Cookie\` زبان Go مسیر ریشه \`Path: "/"\` را تنظیم نکرده است.`,
        });
      }
    }

    // 3. AUTH-SILENT-CATCH (scoped via AUTH_TRY_OP_RE and excluding INFRA_CACHE_TRY_RE)
    if (isAuthFile || hasAuthContent) {
      AUTH_SILENT_CATCH_RE.lastIndex = 0;
      let cm;
      while ((cm = AUTH_SILENT_CATCH_RE.exec(scanText)) !== null) {
        const stripped = cm[1].replace(/\/\*[\s\S]*?\*\//g, "").replace(/\/\/[^\n]*/g, "").trim();
        if (stripped !== "") continue;
        const tryBody = extractPrecedingTryBody(scanText, cm.index);
        const tryHasAuthOp = AUTH_TRY_OP_RE.test(tryBody);
        const tryIsPureInfraCache = Boolean(tryBody && INFRA_CACHE_TRY_RE.test(tryBody) && !tryHasAuthOp);
        if (tryIsPureInfraCache) continue;
        if (!isAuthFile && !tryHasAuthOp) continue;
        if (!matchesAdded(cm[0])) continue;
        violations.push({
          ruleId: "AUTH-SILENT-CATCH",
          file: fname,
          reasonEn: `\`${fname}\` has an empty/comment-only \`catch\` block swallowing auth/session failures.`,
          reasonFa: `فایل \`${fname}\` دارای بلوک \`catch\` خالی/کامنتی است که خطای احراز هویت را بی‌صدا می‌بلعد.`,
        });
      }
    }

    // 4. AUTH-CITIZEN-ID-CASE (excluding HM-0000000 and including .includes()/.indexOf())
    for (const rawLn of lines) {
      const trimmed = rawLn.trim();
      if (!trimmed || /^(?:\/\/|#|\/\*|\*)/.test(trimmed)) continue;
      if (AUTH_CASE_FOLD_RE.test(trimmed)) continue;
      if (!matchesAdded(trimmed)) continue;
      if (AUTH_HM_CASE_RE.test(trimmed)) {
        violations.push({
          ruleId: "AUTH-CITIZEN-ID-CASE",
          file: fname,
          reasonEn: `\`${fname}\` compares \`HM-*\` Citizen-ID literal case-sensitively without case folding.`,
          reasonFa: `فایل \`${fname}\` شناسه شهروندی (\`HM-*\`) را بدون نرمال‌سازی حروف کوچک/بزرگ مقایسه کرده است.`,
        });
        continue;
      }
      if (AUTH_CITIZEN_LIST_INCLUDES_RE.test(trimmed)) {
        violations.push({
          ruleId: "AUTH-CITIZEN-ID-CASE",
          file: fname,
          reasonEn: `\`${fname}\` uses case-sensitive \`.includes()\`/\`.indexOf()\` on Citizen-ID without case folding.`,
          reasonFa: `فایل \`${fname}\` از \`.includes()\`/\`.indexOf()\` حساس به حروف بزرگ/کوچک روی شناسه شهروندی استفاده کرده است.`,
        });
        continue;
      }
      if (AUTH_CITIZEN_VAR_CASE_RE.test(trimmed) && !AUTH_EMPTY_CMP_RE.test(trimmed) && /(?:===?|!==?)/.test(trimmed)) {
        violations.push({
          ruleId: "AUTH-CITIZEN-ID-CASE",
          file: fname,
          reasonEn: `\`${fname}\` compares Citizen-ID / \`HM-*\` case-sensitively without case folding.`,
          reasonFa: `فایل \`${fname}\` شناسه شهروندی (\`HM-*\`) را بدون نرمال‌سازی حروف کوچک/بزرگ مقایسه کرده است.`,
        });
      }
    }
  }
  return violations;
}

function extractAddedLines(patch = "") {
  return String(patch || "")
    .split(/\r?\n/)
    .filter((line) => line.startsWith("+") && !line.startsWith("+++"))
    .map((line) => line.slice(1));
}

function extractRemovedLines(patch = "") {
  return String(patch || "")
    .split(/\r?\n/)
    .filter((line) => line.startsWith("-") && !line.startsWith("---"))
    .map((line) => line.slice(1));
}

function escapeTableCell(text = "") {
  return String(text || "")
    .replace(/\|/g, "\\|")
    .replace(/\r?\n+/g, "<br>");
}

function extractTaskUid(prTitle = "", prBody = "", explicitTaskUid = "") {
  const direct = String(explicitTaskUid || "").trim();
  if (direct) return direct.toUpperCase();
  const uidLine = String(prBody || "").match(/\*?\*?Task-UIDs?:?\*?\*?:?\s*([^\n\r]+)/i);
  const fromBodyLine = uidLine ? uidLine[1].match(TASK_UID_RE) || [] : [];
  if (fromBodyLine.length > 0) return fromBodyLine[0].toUpperCase();
  const fromTitle = String(prTitle || "").match(TASK_UID_RE) || [];
  if (fromTitle.length > 0) return fromTitle[0].toUpperCase();
  const fromBodyAny = String(prBody || "").match(TASK_UID_RE) || [];
  if (fromBodyAny.length > 0) return fromBodyAny[0].toUpperCase();
  return "";
}

export function isDependabotManifestScopeAllowed(changedFiles = []) {
  const normalized = (Array.isArray(changedFiles) ? changedFiles : [])
    .map((f) => String(typeof f === "string" ? f : f?.filename || "").trim().replace(/\\/g, "/"))
    .filter(Boolean);
  if (normalized.length === 0) return false;
  return normalized.every((p) => !p.split("/").includes("..") && DEPENDABOT_ALLOWED_FILE_RE.test(p));
}

export function isDependabotPullRequest({
  author = "",
  headRef = "",
  isDependabot = false,
  authorId = null,
  authorType = "",
  changedFiles = null,
} = {}) {
  // GAP-GOV-004: NEVER trust headRef.startsWith("dependabot/") or unverified flags/labels
  void headRef;
  const login = String(author || "").trim().toLowerCase();
  if (login !== "dependabot[bot]") return false;
  const hasExplicitIdentity = authorId !== null && authorId !== undefined && authorId !== "" || Boolean(String(authorType || "").trim());
  const actorVerified = hasExplicitIdentity
    ? Number(authorId) === DEPENDABOT_USER_ID || String(authorType || "").trim().toLowerCase() === "bot"
    : Boolean(isDependabot) || login === "dependabot[bot]";
  if (!actorVerified) return false;
  if (Array.isArray(changedFiles) && changedFiles.length > 0 && !isDependabotManifestScopeAllowed(changedFiles)) {
    return false;
  }
  return true;
}

export function buildDependabotMaintTaskUid(repoSlug = "") {
  const clean = String(repoSlug || "REPO")
    .replace(/^WORLD-OF-METARANG\//i, "")
    .trim()
    .toUpperCase()
    .replace(/[^A-Z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return `MR-MAINT-DEPS-${clean || "REPO"}`;
}

function computeSeverityWeight(title = "", body = "", labels = []) {
  const lblSet = new Set(
    (Array.isArray(labels) ? labels : [])
      .map((l) => String(typeof l === "string" ? l : l?.name || "").trim().toLowerCase())
      .filter(Boolean)
  );
  const text = `${title}\n${body}`.toUpperCase();
  if (lblSet.has("tier:l4-architect") || text.includes("CRITICAL")) return 4;
  if (lblSet.has("tier:l3-advanced") || text.includes("HIGH") || text.includes("SEC-") || lblSet.has("security") || lblSet.has("bug")) return 3;
  if (lblSet.has("tier:l2-standard") || text.includes("MEDIUM")) return 2;
  if (text.includes("LOW")) return 1;
  return 0;
}

function computePriorityTuple(meta = {}, { assumePeerLinkedIfMinimal = false } = {}) {
  const prNum = Number(meta.prNumber || meta.pr_number || 999999999);
  const title = String(meta.title || meta.prTitle || "");
  const body = String(meta.body || meta.prBody || "");
  const author = String(meta.author || meta.prAuthor || "");
  const headRef = String(meta.headRef || meta.head_ref || "");
  const labels = Array.isArray(meta.labels) ? meta.labels : [];
  const hasMetadata = Boolean(
    title ||
    body ||
    author ||
    headRef ||
    labels.length > 0 ||
    meta.isBot !== undefined ||
    meta.is_bot !== undefined ||
    meta.isDependabot !== undefined ||
    meta.is_dependabot !== undefined
  );

  if (!hasMetadata && assumePeerLinkedIfMinimal) {
    // Legacy minimal overlap entry `{ prNumber, files }`: treat as same-tier human peer so smaller PR# deterministically wins
    return [0, -3, prNum];
  }

  const isDep = isDependabotPullRequest({
    author,
    headRef,
    isDependabot: Boolean(meta.isDependabot || meta.is_dependabot),
  });
  const isBot = Boolean(meta.isBot || meta.is_bot || author.toLowerCase().endsWith("[bot]") || isDep);
  const taskUid = String(meta.taskUid || meta.task_uid || extractTaskUid(title, body)).toUpperCase();
  const hasRealTaskUid = Boolean(taskUid) && !taskUid.startsWith("MR-MAINT-DEPS-");

  let tier = 1;
  if (isDep) tier = 3;
  else if (isBot) tier = 2;
  else if (hasRealTaskUid) tier = 0;

  const sev = computeSeverityWeight(title, body, labels);
  return [tier, -sev, prNum];
}

function comparePriorityTuples(a, b) {
  for (let i = 0; i < Math.min(a.length, b.length); i++) {
    if (a[i] !== b[i]) return a[i] - b[i];
  }
  return 0;
}

const DEPENDABOT_LEASE_TTL_MS = 7 * 24 * 3600 * 1000;
const FAILING_CI_CONCLUSIONS = new Set(["failure", "timed_out", "cancelled", "action_required"]);

function extractDependabotPackageScope(meta = {}) {
  const headRef = String(meta.headRef || meta.head_ref || "").trim().toLowerCase();
  if (headRef.startsWith("dependabot/")) {
    const parts = headRef.split("/").filter(Boolean);
    if (parts.length >= 3) {
      return parts.slice(1).join("/");
    }
  }
  const title = String(meta.title || meta.prTitle || "").trim().toLowerCase();
  const m = title.match(/\bbump\s+([a-z0-9@._/-]+)\s+from\b/i);
  return m ? m[1] : "";
}

export function isDependabotLeaseStaleOrFailing(meta = {}, nowMs = Date.now()) {
  const isDep = isDependabotPullRequest({
    author: meta.author || meta.prAuthor || "",
    headRef: meta.headRef || meta.head_ref || "",
    isDependabot: Boolean(meta.isDependabot || meta.is_dependabot),
  });
  if (!isDep) return false;

  if (Boolean(meta.ciFailing || meta.ci_failing)) return true;
  if (Boolean(meta.isStale || meta.is_stale)) return true;
  if (Boolean(meta.draft)) return true;

  const conclusion = String(meta.ciConclusion || meta.ci_conclusion || "").trim().toLowerCase();
  if (FAILING_CI_CONCLUSIONS.has(conclusion)) return true;

  const mergeableState = String(meta.mergeableState || meta.mergeable_state || "").trim().toLowerCase();
  if (mergeableState === "dirty" || mergeableState === "behind") return true;

  const labels = Array.isArray(meta.labels) ? meta.labels : [];
  for (const l of labels) {
    const name = String(typeof l === "string" ? l : l?.name || "").trim().toLowerCase();
    if (name === "arbitration:veto" || name === "stale") return true;
  }

  const updatedRaw = String(meta.updatedAt || meta.updated_at || "").trim();
  if (updatedRaw) {
    const updatedMs = Date.parse(updatedRaw);
    if (!Number.isNaN(updatedMs) && nowMs - updatedMs > DEPENDABOT_LEASE_TTL_MS) {
      return true;
    }
  }
  return false;
}

function detectSupersededOverlap(myMeta, otherMeta, sharedFiles = [], stageBranch = "staging") {
  const myNum = Number(myMeta.prNumber || 0);
  const otherNum = Number(otherMeta.prNumber || 0);
  const myUid = String(myMeta.taskUid || "").toUpperCase();
  const otherUid = String(otherMeta.taskUid || "").toUpperCase();
  const otherTitle = String(otherMeta.title || "");
  const myIsBot = Boolean(myMeta.isBot);
  const otherIsBot = Boolean(otherMeta.isBot);
  const myIsDep = isDependabotPullRequest({
    author: myMeta.author || "",
    headRef: myMeta.headRef || "",
    isDependabot: Boolean(myMeta.isDependabot),
  });
  const otherIsDep = isDependabotPullRequest({
    author: otherMeta.author || "",
    headRef: otherMeta.headRef || "",
    isDependabot: Boolean(otherMeta.isDependabot),
  });

  // TH-04 Promotion Protection (GOV-STAGE-11): never auto-close official stage promotion PRs
  if (
    isOfficialStagePromotionPr({
      baseRef: otherMeta.baseRef || otherMeta.base_ref || "",
      headRef: otherMeta.headRef || otherMeta.head_ref || "",
      labels: otherMeta.labels || [],
      stageBranch,
    })
  ) {
    return null;
  }

  // 1. Exact same Task-UID: newer / human PR supersedes older duplicate PR
  if (myUid && otherUid && myUid === otherUid && !myUid.startsWith("MR-MAINT-DEPS-")) {
    if ((!myIsBot && otherIsBot) || myNum > otherNum) {
      return "SUPERSEDED_SAME_TASK_UID";
    }
  }

  // 2. Stale staging-promotion (`Promote staging to main`) or older bot PR overlapping metarang-core.yml vs linked MR-FIX PR
  if (
    sharedFiles.includes(".github/workflows/metarang-core.yml") &&
    myUid.startsWith("MR-FIX-") &&
    !myIsBot
  ) {
    if (STAGING_PROMOTE_RE.test(otherTitle) || (otherIsBot && otherNum < myNum)) {
      return "SUPERSEDED_STALE_WORKFLOW_PR";
    }
  }

  // 3. Newer Dependabot PR targeting the same dependency scope supersedes older Dependabot PR
  if (myIsDep && otherIsDep && myNum > otherNum) {
    const myScope = extractDependabotPackageScope(myMeta);
    const otherScope = extractDependabotPackageScope(otherMeta);
    if (myScope && otherScope && myScope === otherScope) {
      return "SUPERSEDED_DEPENDABOT_PR";
    }
  }

  return null;
}

export function resolveTh04PriorityLease(myPr = {}, concurrentOverlaps = [], stageBranch = "staging", nowMs = Date.now()) {
  const activeBlockers = [];
  const queuedFollowers = [];
  const supersededPrs = [];
  const releasedDependabotLeases = [];

  const myKey = computePriorityTuple(myPr);

  for (const ov of Array.isArray(concurrentOverlaps) ? concurrentOverlaps : []) {
    const shared = Array.isArray(ov?.files) ? ov.files : [];
    if (!shared.length) continue;

    const otherNum = Number(ov.prNumber || ov.pr_number || 0);
    const otherAuthor = String(ov.author || ov.prAuthor || "");
    const otherHeadRef = String(ov.headRef || ov.head_ref || "");
    const otherBaseRef = String(ov.baseRef || ov.base_ref || "");
    const otherIsDep = isDependabotPullRequest({
      author: otherAuthor,
      headRef: otherHeadRef,
      isDependabot: Boolean(ov.isDependabot || ov.is_dependabot),
    });
    const otherMeta = {
      prNumber: otherNum,
      title: String(ov.title || ov.prTitle || ""),
      body: String(ov.body || ov.prBody || ""),
      author: otherAuthor,
      headRef: otherHeadRef,
      baseRef: otherBaseRef,
      labels: Array.isArray(ov.labels) ? ov.labels : [],
      updatedAt: String(ov.updatedAt || ov.updated_at || ""),
      draft: Boolean(ov.draft),
      ciFailing: Boolean(ov.ciFailing || ov.ci_failing),
      ciConclusion: String(ov.ciConclusion || ov.ci_conclusion || ""),
      mergeableState: String(ov.mergeableState || ov.mergeable_state || ""),
      isStale: Boolean(ov.isStale || ov.is_stale),
      isBot:
        ov.isBot !== undefined || ov.is_bot !== undefined
          ? Boolean(ov.isBot || ov.is_bot)
          : otherAuthor
            ? otherAuthor.toLowerCase().endsWith("[bot]") || otherIsDep
            : undefined,
      isDependabot:
        ov.isDependabot !== undefined || ov.is_dependabot !== undefined
          ? Boolean(ov.isDependabot || ov.is_dependabot)
          : otherIsDep
            ? true
            : undefined,
      taskUid: String(ov.taskUid || ov.task_uid || extractTaskUid(ov.title || "", ov.body || "")).toUpperCase(),
    };

    const supReason = detectSupersededOverlap(myPr, otherMeta, shared, stageBranch);
    if (supReason) {
      supersededPrs.push({ prNumber: otherNum, reason: supReason, files: shared, title: otherMeta.title });
      continue;
    }

    // Stale, failing, draft, or vetoed dependabot[bot] PRs MUST NOT hold indefinite active file leases blocking newer PRs
    if (otherMeta.isDependabot && isDependabotLeaseStaleOrFailing(otherMeta, nowMs)) {
      releasedDependabotLeases.push({
        prNumber: otherNum,
        reason: "STALE_OR_FAILING_DEPENDABOT_LEASE",
        files: shared,
        title: otherMeta.title,
      });
      continue;
    }

    const revSup = detectSupersededOverlap(otherMeta, myPr, shared, stageBranch);
    if (revSup) {
      activeBlockers.push({
        prNumber: otherNum,
        files: shared,
        priorityKey: computePriorityTuple(otherMeta, { assumePeerLinkedIfMinimal: true }),
        supersededByOther: true,
        reason: revSup,
      });
      continue;
    }

    const otherKey = computePriorityTuple(otherMeta, { assumePeerLinkedIfMinimal: true });
    if (comparePriorityTuples(otherKey, myKey) < 0) {
      activeBlockers.push({
        prNumber: otherNum,
        files: shared,
        priorityKey: otherKey,
        supersededByOther: false,
      });
    } else {
      queuedFollowers.push({
        prNumber: otherNum,
        files: shared,
        priorityKey: otherKey,
      });
    }
  }

  activeBlockers.sort((a, b) => comparePriorityTuples(a.priorityKey, b.priorityKey));
  queuedFollowers.sort((a, b) => comparePriorityTuples(a.priorityKey, b.priorityKey));

  if (activeBlockers.length === 0) {
    return {
      status: queuedFollowers.length > 0 ? "LEASE_HOLDER" : "ISOLATED",
      leaseHolderPr: Number(myPr.prNumber || 0),
      activeBlockers: [],
      queuedFollowers,
      supersededPrs,
      releasedDependabotLeases,
    };
  }

  return {
    status: "QUEUED_BEHIND_LEASE_HOLDER",
    leaseHolderPr: activeBlockers[0].prNumber,
    activeBlockers,
    queuedFollowers,
    supersededPrs,
    releasedDependabotLeases,
  };
}

export function buildArbitrationDedupKey({
  repo = "",
  prNumber = 0,
  headSha = "",
  evaluationKind = DEFAULT_EVALUATION_KIND,
} = {}) {
  const cleanRepo = String(repo || "").replace(/^WORLD-OF-METARANG\//i, "").trim().toLowerCase();
  const num = Number(prNumber) || 0;
  const sha = String(headSha || "").trim().toLowerCase();
  const kind = String(evaluationKind || DEFAULT_EVALUATION_KIND).trim().toLowerCase();
  return `${cleanRepo}#${num}@${sha}:${kind}`;
}

export function buildArbitrationBoxMarker({
  repo = "",
  prNumber = 0,
  headSha = "",
  evaluationKind = DEFAULT_EVALUATION_KIND,
  verdict = "APPROVE",
} = {}) {
  const cleanRepo = String(repo || "").replace(/^WORLD-OF-METARANG\//i, "").trim();
  const meta = {
    repo: cleanRepo,
    pr: Number(prNumber) || 0,
    sha: String(headSha || "").trim().toLowerCase(),
    kind: String(evaluationKind || DEFAULT_EVALUATION_KIND).trim(),
    verdict: String(verdict || "APPROVE").trim().toUpperCase(),
  };
  return `${ARBITRATION_BOX_MARKER_PREFIX}${JSON.stringify(meta)} -->`;
}

export function extractArbitrationBoxMarkers(markdown = "") {
  const found = [];
  const text = String(markdown || "");
  ARBITRATION_BOX_MARKER_RE.lastIndex = 0;
  let match;
  while ((match = ARBITRATION_BOX_MARKER_RE.exec(text)) !== null) {
    try {
      const parsed = JSON.parse(match[1]);
      if (parsed && typeof parsed === "object") {
        found.push(parsed);
      }
    } catch {
      // Ignore malformed markers
    }
  }
  return found;
}

export function hasMatchingSameShaArbitrationBox(entries = [], target = {}) {
  const expectedKey = buildArbitrationDedupKey(target);
  if (!expectedKey || !target.headSha) return false;
  const expectedVerdict = target.verdict ? String(target.verdict).trim().toUpperCase() : "";
  for (const entry of Array.isArray(entries) ? entries : []) {
    const body = typeof entry === "string" ? entry : String(entry?.body || "");
    if (!body || !body.includes(ARBITRATION_BOX_MARKER_PREFIX)) continue;
    const markers = extractArbitrationBoxMarkers(body);
    for (const m of markers) {
      const candidateKey = buildArbitrationDedupKey({
        repo: m.repo,
        prNumber: m.pr,
        headSha: m.sha,
        evaluationKind: m.kind,
      });
      if (candidateKey === expectedKey) {
        if (expectedVerdict && String(m.verdict || "").trim().toUpperCase() !== expectedVerdict) {
          continue;
        }
        return true;
      }
    }
  }
  return false;
}

function recordSeenArbitrationKey(dedupKey) {
  if (!dedupKey) return;
  if (SEEN_ARBITRATION_DELIVERIES.size >= MAX_SEEN_RETRY_KEYS) {
    const oldest = SEEN_ARBITRATION_DELIVERIES.values().next().value;
    if (oldest !== undefined) SEEN_ARBITRATION_DELIVERIES.delete(oldest);
  }
  SEEN_ARBITRATION_DELIVERIES.add(dedupKey);
}

export function clearArbitrationRetryCache() {
  SEEN_ARBITRATION_DELIVERIES.clear();
}

export function inferPrTaxonomyMetadata(pr = {}, repoSlug = "", repoRegistry = null) {
  const cleanRepo = String(repoSlug || pr?.base?.repo?.name || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim();
  const repos = Array.isArray(repoRegistry?.repositories) ? repoRegistry.repositories : [];
  const repoEntry = repos.find((r) => String(r.name || r.repo_slug || "").toLowerCase() === cleanRepo.toLowerCase()) || null;

  const existingLabels = (pr.labels || []).map((l) => (typeof l === "string" ? l : l?.name)).filter(Boolean);
  const existingSet = new Set(existingLabels);
  const desired = [];

  if (!existingLabels.some((l) => l.startsWith("domain:"))) {
    desired.push(`domain:${mapRepoToDomain(cleanRepo, repoEntry)}`);
  }
  if (!existingLabels.some((l) => l.startsWith("target:"))) {
    desired.push(`target:${cleanRepo}`);
  }
  if (!existingLabels.some((l) => l.startsWith("track:"))) {
    desired.push("track:open-source");
  }
  if (!existingLabels.some((l) => /^tier:L[1-4]-/i.test(l))) {
    const text = `${pr.title || ""}\n${pr.body || ""}`;
    const tierMatch = text.match(/\b(L1-starter|L2-standard|L3-advanced|L4-architect)\b/i);
    if (tierMatch) {
      desired.push(`tier:${tierMatch[1]}`);
    } else if (/^docs(\(|:)/i.test(pr.title || "")) {
      desired.push("tier:L2-standard");
    } else if (/security|governance|arbitration|contract|schema/i.test(text)) {
      desired.push("tier:L4-architect");
    } else {
      desired.push("tier:L3-advanced");
    }
  }

  const labelsToAdd = [...new Set(desired.filter((lbl) => !existingSet.has(lbl)))];
  const currentAssignees = (pr.assignees || []).map((a) => a?.login).filter(Boolean);
  const authorLogin = String(pr.user?.login || "").trim();
  const isBotAuthor = pr.user?.type === "Bot" || authorLogin.endsWith("[bot]");
  const assigneesToAdd = currentAssignees.length === 0 && authorLogin && !isBotAuthor ? [authorLogin] : [];

  return {
    repoSlug: cleanRepo,
    labelsToAdd,
    assigneesToAdd,
  };
}

export function evaluateFiveVaultArbitration(context = {}) {
  const repo = String(context.repo || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim();
  const prNumber = Number(context.prNumber || context.pr_number || 0);
  const prTitle = String(context.prTitle || "");
  const prBody = String(context.prBody || "");
  const prAuthor = String(context.prAuthor || context.author || "").trim();
  const prHeadRef = String(context.prHeadRef || context.headRef || "").trim();
  const prBaseRef = String(context.prBaseRef || context.baseRef || context.pr_base_ref || "").trim();
  const headSha = String(context.headSha || context.head_sha || "").trim();
  const dokployStageEnabled = Boolean(context.dokployStageEnabled ?? context.dokploy_stage_enabled ?? false);
  const stageBranch = String(context.stageBranch || context.stage_branch || "staging").trim() || "staging";
  const stageHeadSha = String(context.stageHeadSha || context.stage_head_sha || "").trim();
  const prComments = Array.isArray(context.prComments || context.pr_comments)
    ? (context.prComments || context.pr_comments)
    : [];
  const shortSha = headSha ? headSha.slice(0, 8) : "N/A";
  const evaluatedAt = String(context.evaluatedAt || new Date().toISOString());
  const evaluationKind = String(context.evaluationKind || DEFAULT_EVALUATION_KIND).trim();
  const rawLabels = Array.isArray(context.prLabels)
    ? context.prLabels
    : Array.isArray(context.labels)
      ? context.labels
      : [];
  const prLabels = new Set(
    rawLabels
      .map((l) => String(typeof l === "string" ? l : l?.name || "").trim().toLowerCase())
      .filter(Boolean)
  );
  const files = Array.isArray(context.files) ? context.files : [];
  const prAuthorId = context.prAuthorId ?? context.pr_author_id ?? context.authorId ?? context.author_id ?? null;
  const prAuthorType = String(context.prAuthorType || context.pr_author_type || context.authorType || context.author_type || "").trim();
  const isDependabot = isDependabotPullRequest({
    author: prAuthor,
    headRef: prHeadRef,
    authorId: prAuthorId,
    authorType: prAuthorType,
    changedFiles: files,
    isDependabot: Boolean(context.isDependabot || context.is_dependabot),
  });
  const isTrustedAutoMerge = prLabels.has("automation:auto-merge") && TRUSTED_AUTOMERGE_ACTORS.has(prAuthor.toLowerCase());
  const isBot = Boolean(
    isDependabot ||
    isTrustedAutoMerge ||
    prAuthorType.toLowerCase() === "bot" ||
    TRUSTED_AUTOMERGE_ACTORS.has(prAuthor.toLowerCase()) ||
    (Boolean(context.isBot) && !prAuthorType && (!prAuthor || prAuthor.toLowerCase().endsWith("[bot]")))
  );
  const concurrentOverlaps = Array.isArray(context.concurrentOverlaps) ? context.concurrentOverlaps : [];
  const baseDocRevs = context.baseDocRevs && typeof context.baseDocRevs === "object" ? context.baseDocRevs : {};
  const headDocRevs = context.headDocRevs && typeof context.headDocRevs === "object" ? context.headDocRevs : {};

  const isOfficialPromotion = isOfficialStagePromotionPr({
    baseRef: prBaseRef,
    headRef: prHeadRef,
    labels: prLabels,
    stageBranch,
  });
  const isBugfixPr =
    prLabels.has("bug") ||
    BUGFIX_BRANCH_RE.test(prHeadRef) ||
    BUGFIX_TITLE_RE.test(prTitle.trim());
  const modifiedRuntimeFiles = files
    .filter((f) => {
      const fname = String(f.filename || "");
      return String(f.status || "") !== "removed" && RUNTIME_CODE_RE.test(fname) && !TEST_FILE_RE.test(fname);
    })
    .map((f) => String(f.filename));
  const modifiedRuntimeOutsideDocsCi = modifiedRuntimeFiles.filter(
    (fn) => !fn.startsWith(".github/") && !fn.startsWith("docs/") && !fn.toLowerCase().endsWith(".md")
  );
  const touchedTestFiles = files
    .filter((f) => String(f.status || "") !== "removed" && TEST_FILE_RE.test(String(f.filename || "")))
    .map((f) => String(f.filename));

  let resolvedTaskUid = extractTaskUid(prTitle, prBody, context.taskUid || context.task_uid);
  let autoBoundMaintUid = "";
  if (!resolvedTaskUid && isDependabot) {
    autoBoundMaintUid = buildDependabotMaintTaskUid(repo);
    resolvedTaskUid = autoBoundMaintUid;
  }

  const votes = [];

  // 1. arbiter:task-hub — Task-UID scope, linkage, TH-04 Priority-Lease & TH-05 Stage-First Routing
  const thFindings = [];
  if (!isBot && !isDependabot) {
    const uidLine = prBody.match(/\*?\*?Task-UIDs?:?\*?\*?:?\s*([^\n\r]+)/i);
    const uids = uidLine ? uidLine[1].match(TASK_UID_RE) || [] : [];
    if (uids.length === 0) {
      thFindings.push({
        ruleCode: "TH-01",
        evidence: "PR body metadata (`Task-UID`)",
        reasonEn: "Missing valid `Task-UID` (`EP-*` or `MR-*`) in PR metadata.",
        reasonFa: "شناسه معتبر `Task-UID` با الگوی `EP-*` یا `MR-*` در بدنه PR ثبت نشده است.",
        remediationEn: "Add `- **Task-UID:** `MR-...`` to the PR description linking an approved `WORLD-OF-METARANG/task-hub` issue, then push a new commit or synchronize the PR.",
        remediationFa: "خط `- **Task-UID:** `MR-...`` را مطابق ایشوی مصوب `WORLD-OF-METARANG/task-hub` به توضیحات PR اضافه کنید و کامیت جدید ارسال نمایید.",
      });
    }
    const missingHash = prBody.match(MISSING_HASH_RE);
    if (missingHash) {
      thFindings.push({
        ruleCode: "TH-02",
        evidence: `PR body ref (\`task-hub${missingHash[1]}\`)`,
        reasonEn: `Malformed Hub ref missing '#': use \`Refs WORLD-OF-METARANG/task-hub#${missingHash[1]}\`.`,
        reasonFa: `ارجاع ایشوی مرکزی فاقد علامت \`#\` است؛ باید به صورت \`Refs WORLD-OF-METARANG/task-hub#${missingHash[1]}\` نوشته شود.`,
        remediationEn: `Replace \`task-hub${missingHash[1]}\` in the PR body with \`Refs WORLD-OF-METARANG/task-hub#${missingHash[1]}\` (or \`Closes WORLD-OF-METARANG/task-hub#${missingHash[1]}\`).`,
        remediationFa: `عبارت \`task-hub${missingHash[1]}\` را در متن PR به \`Refs WORLD-OF-METARANG/task-hub#${missingHash[1]}\` اصلاح کنید.`,
      });
    }
    if (!VALID_LINK_RE.test(prBody)) {
      thFindings.push({
        ruleCode: "TH-03",
        evidence: "PR body linkage (`Refs`/`Closes #N`)",
        reasonEn: "Missing linked Hub/sub-issue reference (`Refs` or `Closes WORLD-OF-METARANG/task-hub#<N>`).",
        reasonFa: "ارجاع به ایشوی مرکزی یا ساب‌ایشو (`Refs` یا `Closes WORLD-OF-METARANG/task-hub#<N>`) در متن PR وجود ندارد.",
        remediationEn: "Add `Refs WORLD-OF-METARANG/task-hub#<N>` or `Closes WORLD-OF-METARANG/<repo>#<N>` to the PR body so governance traceability and XP attribution can link cleanly.",
        remediationFa: "عبارت `Refs WORLD-OF-METARANG/task-hub#<N>` یا `Closes WORLD-OF-METARANG/<repo>#<N>` را در بدنه PR درج کنید.",
      });
    }

    const labelActors = Object.fromEntries(
      Object.entries(context?.labelActors || {}).map(([k, v]) => [String(k).toLowerCase(), String(v || "").toLowerCase()])
    );
    const hasLabelActors = Object.keys(labelActors).length > 0;
    const hotfixVerified =
      prLabels.has("hotfix:emergency-main") &&
      (!hasLabelActors || labelActors["hotfix:emergency-main"] === "hosseinqadiri");
    if (prLabels.has("hotfix:emergency-main") && hasLabelActors && labelActors["hotfix:emergency-main"] !== "hosseinqadiri") {
      thFindings.push({
        ruleCode: "TH-05",
        evidence: `LABEL_SPOOF_VETO: hotfix:emergency-main by ${labelActors["hotfix:emergency-main"] || "unknown"}`,
        reasonEn: `TH-05 (LABEL_SPOOF_VETO): Protected label \`hotfix:emergency-main\` was applied by \`${labelActors["hotfix:emergency-main"] || "unknown"}\` — only \`hosseinqadiri\` may apply it.`,
        reasonFa: `قاعده TH-05: برچسب اضطراری \`hotfix:emergency-main\` توسط کاربر غیرمجاز ثبت شده و تنها توسط \`hosseinqadiri\` معتبر است.`,
        remediationEn: "Remove the spoofed label or have `hosseinqadiri` apply it personally.",
        remediationFa: "برچسب غیرمجاز را حذف کنید یا تنها با تأیید شخصی `hosseinqadiri` اعمال نمایید.",
      });
    }
    if (prLabels.has("override:architect") && hasLabelActors && labelActors["override:architect"] !== "hosseinqadiri") {
      thFindings.push({
        ruleCode: "TH-05",
        evidence: `LABEL_SPOOF_VETO: override:architect by ${labelActors["override:architect"] || "unknown"}`,
        reasonEn: `TH-05 (LABEL_SPOOF_VETO): Protected label \`override:architect\` was applied by \`${labelActors["override:architect"] || "unknown"}\` — only \`hosseinqadiri\` may apply it.`,
        reasonFa: `قاعده TH-05: برچسب \`override:architect\` توسط کاربر غیرمجاز ثبت شده و تنها توسط \`hosseinqadiri\` معتبر است.`,
        remediationEn: "Remove the spoofed label or have `hosseinqadiri` apply it personally.",
        remediationFa: "برچسب غیرمجاز را حذف کنید.",
      });
    }

    // TH-05 (GOV-STAGE-11): Stage-First runtime bugfix routing on Dokploy stage-enabled repos
    if (
      dokployStageEnabled &&
      isBugfixPr &&
      prBaseRef.toLowerCase() === "main" &&
      modifiedRuntimeOutsideDocsCi.length > 0 &&
      !hotfixVerified &&
      !isOfficialPromotion
    ) {
      const sampleRt = modifiedRuntimeOutsideDocsCi.slice(0, 4).join(", ");
      thFindings.push({
        ruleCode: "TH-05",
        evidence: `base=\`main\` (expected \`${stageBranch}\`): ${sampleRt}`,
        reasonEn: `TH-05 (GOV-STAGE-11): Runtime bugfix PR on Dokploy stage-enabled repo \`${repo}\` targeted \`main\` directly (${sampleRt}). Retarget to \`${stageBranch}\` first or apply \`hotfix:emergency-main\`.`,
        reasonFa: `قاعده TH-05 (GOV-STAGE-11): این PR رفع باگ اجرایی در مخزن Dokploy (\`${repo}\`) مستقیماً شاخه \`main\` را هدف گرفته است؛ ابتدا باید به شاخه \`${stageBranch}\` ارسال شود (یا برچسب اضطراری \`hotfix:emergency-main\` داشته باشد).`,
        remediationEn: `Change the PR base branch from \`main\` to \`${stageBranch}\`, verify Dokploy Stage QA + k6 audit, then promote cleanly via \`${stageBranch} -> main\` or \`promote/<TASK-UID> -> main\`.`,
        remediationFa: `شاخه مقصد PR را به \`${stageBranch}\` تغییر دهید، تست Dokploy Stage و k6 را پاس کنید و سپس از طریق PR رسمی ارتقا به \`main\` منتقل نمایید.`,
      });
    }
  }

  const th04Lease = resolveTh04PriorityLease(
    {
      prNumber,
      title: prTitle,
      body: prBody,
      author: prAuthor,
      headRef: prHeadRef,
      baseRef: prBaseRef,
      labels: [...prLabels],
      isBot,
      isDependabot,
      taskUid: resolvedTaskUid,
    },
    concurrentOverlaps,
    stageBranch
  );

  if (th04Lease.status === "QUEUED_BEHIND_LEASE_HOLDER") {
    for (const blocker of th04Lease.activeBlockers) {
      const sampleFiles = blocker.files.slice(0, 5).map((fn) => `\`${fn}\``).join(", ");
      const rawFiles = blocker.files.slice(0, 5).join(", ");
      thFindings.push({
        ruleCode: "TH-04-QUEUED",
        evidence: `Queued behind Lease-Holder PR #${blocker.prNumber}: ${sampleFiles}`,
        reasonEn: `TH-04-QUEUED: Queued behind active Lease-Holder PR #${blocker.prNumber} on overlapping file(s): ${rawFiles}.`,
        reasonFa: `در صف ادغام پس از دارنده مجوز فعال (Lease-Holder) PR #${blocker.prNumber} روی فایل(های) مشترک: ${sampleFiles}.`,
        remediationEn: `Wait for active Lease-Holder PR #${blocker.prNumber} to merge/close; upon merge, the governance worker will automatically trigger \`update-branch\` / \`@dependabot rebase\` and re-run arbitration to promote this PR to Lease-Holder.`,
        remediationFa: `منتظر ادغام/بسته‌شدن PR #${blocker.prNumber} (دارنده اجاره ادغام) بمانید؛ پس از ادغام آن، ورکر حاکمیتی به صورت خودکار شاخه را به‌روزرسانی (\`update-branch\` یا \`@dependabot rebase\`) کرده و داوری را مجدداً اجرا می‌کند.`,
      });
    }
  }

  const privilegeEscalationViolations = scanPrFilesForPrivilegeEscalation(files, { isBot });
  for (const pv of privilegeEscalationViolations) {
    if (pv.ruleCode === "PRIV-03") {
      thFindings.push({
        ruleCode: "PRIV-03",
        evidence: `\`${pv.file}:${pv.line}\``,
        reasonEn: `PRIV-03 (GOV-PRIV-13): ${pv.message}`,
        reasonFa: `قاعده PRIV-03 (GOV-PRIV-13): اقدام ربات/CI/اسکریپت به تغییر حساب شهروندی یا نقش دیتابیسی در \`${pv.file}:${pv.line}\` مطلقاً ممنوع است.`,
        remediationEn: `Remove the restricted CLI/DB identity or RBAC mutation from \`${pv.file}\`; autonomous bots and workflows are constitutionally barred from modifying admin/citizen privileges.`,
        remediationFa: `دستور تغییر حساب یا نقش دیتابیسی را از \`${pv.file}\` حذف کنید؛ ربات‌ها و ورک‌فلوها مطلقاً مجاز به تغییر دسترسی ادمین/شهروند نیستند.`,
      });
    }
  }
  if (privilegeEscalationViolations.length > 0) {
    thFindings.push({
      ruleCode: "PRIV-04",
      evidence: `ZERO_OVERRIDE (${privilegeEscalationViolations.length} violation(s) -> channel ${CENTRAL_SECURITY_CHANNEL_ID})`,
      reasonEn: `PRIV-04 (GOV-PRIV-13 ZERO_OVERRIDE): ${privilegeEscalationViolations.length} privilege escalation violation(s) detected — immediate merge block and P0 Cyber-Security alert dispatched to channel ${CENTRAL_SECURITY_CHANNEL_ID}.`,
      reasonFa: `قاعده PRIV-04 (GOV-PRIV-13 ZERO_OVERRIDE): تعداد ${privilegeEscalationViolations.length} تخلف ارتقای دسترسی شناسایی شد — ادغام فوراً مسدود شده و هشدار P0 امنیت سایبری به کانال ${CENTRAL_SECURITY_CHANNEL_ID} ارسال می‌شود.`,
      remediationEn: "Remove all unauthorized admin/super-admin grants and user/citizen DB mutations immediately.",
      remediationFa: "تمامی کدهای اعطای دسترسی ادمین/سوپرادمین و دستکاری دیتابیس شهروندان را فوراً حذف کنید.",
    });
  }

  const dataSovereignty = scanDataSovereigntyPrFiles(files, context?.prReviews || [], headSha);
  if (dataSovereignty.data03Blocked) {
    thFindings.push({
      ruleCode: "DATA-03",
      evidence: `${DATA_HOLD_STATUS} (${dataSovereignty.data03Reasons.length} DDL/DML hit(s))`,
      reasonEn: `DATA-03 (GOV-DATA-14 ${DATA_HOLD_STATUS}): Table creation/drop/rename, column drop/alter, or central row deletion requires an APPROVED PR review by \`hosseinqadiri\` on exact \`head_sha\` containing \`[ARCHITECT-DATA-APPROVED: HM-2000001]\`.`,
      reasonFa: `قاعده DATA-03 (GOV-DATA-14): ایجاد/حذف/تغییر نام جدول، حذف ستون یا حذف ردیف داده مرکزی نیازمند تأیید شخصی \`hosseinqadiri\` روی همین \`head_sha\` با توکن \`[ARCHITECT-DATA-APPROVED: HM-2000001]\` است.`,
      remediationEn: "Request a personal APPROVED review from `hosseinqadiri` on the current `head_sha` with `[ARCHITECT-DATA-APPROVED: HM-2000001]`.",
      remediationFa: "تأیید شخصی `hosseinqadiri` روی همین `head_sha` با عبارت `[ARCHITECT-DATA-APPROVED: HM-2000001]` را ثبت کنید.",
    });
  }

  const autonomyEval = evaluateAutonomyGuard({
    repo,
    prBody,
    prAuthor,
    prAuthorType: context?.prAuthorType || context?.pr_author_type || "",
    baseRef: prBaseRef,
    headSha,
    files,
    prReviews: context?.prReviews || [],
    prComments: context?.prComments || [],
    prReviewComments: context?.prReviewComments || [],
    isBugfixPr,
    linkedIssue: context?.linkedIssue || null,
    infraLockedIssues: context?.infraLockedIssues || [],
    rosterVerifiedLogins: context?.rosterVerifiedLogins || [],
    headRef: context?.prHeadRef || "",
    stagingHeadSha: context?.stageHeadSha || "",
    linkedStagingPrs: context?.linkedStagingPrs || [],
    openStageQaDeltaPrs: context?.openStageQaDeltaPrs || [],
    linkFailed: Boolean(context?.stageQaLinkFailed),
    codeownersLogins: context?.codeownersLogins || [],
    domainTeamLogins: context?.domainTeamLogins || [],
  });
  for (const fMsg of autonomyEval.findings || []) {
    const codeMatch = String(fMsg).match(/^(AUTON-0[1-6])/);
    thFindings.push({
      ruleCode: codeMatch ? codeMatch[1] : "AUTON-06",
      evidence: fMsg,
      reasonEn: fMsg,
      reasonFa: fMsg,
      remediationEn: "Resolve GOV-AUTONOMY-15 (AUTON-01..06) finding before merge.",
      remediationFa: "تخلف قانون GOV-AUTONOMY-15 (AUTON-01..06) را پیش از ادغام برطرف کنید.",
    });
  }

  const thPassEvidence =
    th04Lease.status === "LEASE_HOLDER"
      ? `\`TH-04-LEASE\`: ${resolvedTaskUid ? `Task-UID \`${resolvedTaskUid}\`` : "Isolated PR"} · Active Merge Lease Holder (queued: ${th04Lease.queuedFollowers.map((f) => `#${f.prNumber}`).join(", ")})`
      : `\`TH-PASS\`: ${resolvedTaskUid ? `Task-UID \`${resolvedTaskUid}\`${autoBoundMaintUid ? " (Auto-Bound Dependabot)" : ""}` : "Bot/Isolated PR"} · 0 blockers`;

  const thPassReasonsEn = [];
  const thPassReasonsFa = [];
  if (autoBoundMaintUid) {
    thPassReasonsEn.push(`Authorized Dependabot PR auto-bound to maintenance tracker \`${autoBoundMaintUid}\`.`);
    thPassReasonsFa.push(`PR مجاز Dependabot به صورت خودکار به شناسه نگهداری \`${autoBoundMaintUid}\` متصل شد.`);
  }
  if (th04Lease.status === "LEASE_HOLDER") {
    const fList = th04Lease.queuedFollowers.map((f) => `#${f.prNumber}`).join(", ");
    thPassReasonsEn.push(`TH-04: PASS [Active Merge Lease Holder] — holds merge priority over queued PR(s) ${fList}.`);
    thPassReasonsFa.push(`تأیید TH-04 [دارنده مجوز فعال ادغام / Active Lease Holder] — اولویت ادغام نسبت به PRهای صف (${fList}) تایید شد.`);
  }
  if (!thPassReasonsEn.length) {
    thPassReasonsEn.push("Task-UID scope, Hub issue linkage, stage-first routing, and concurrent-PR isolation verified.");
    thPassReasonsFa.push("هم‌ترازی Task-UID، ارجاع ایشوی مرکزی، مسیریابی Stage و نبود تداخل هم‌زمان تأیید شد.");
  }

  votes.push({
    arbiter: "arbiter:task-hub",
    domain: ARBITER_DEFINITIONS[0].domain,
    domainFa: ARBITER_DEFINITIONS[0].domainFa,
    vote: thFindings.length ? "VETO" : "APPROVE",
    ruleCodes: thFindings.length
      ? [...new Set(thFindings.map((f) => f.ruleCode))]
      : th04Lease.status === "LEASE_HOLDER"
        ? ["TH-04-LEASE"]
        : ["TH-PASS"],
    evidence: thFindings.length
      ? thFindings.map((f) => `\`${f.ruleCode}\`: ${f.evidence}`).join("; ")
      : thPassEvidence,
    reasons: thFindings.length ? thFindings.map((f) => f.reasonEn) : thPassReasonsEn,
    reasonsFa: thFindings.length ? thFindings.map((f) => f.reasonFa) : thPassReasonsFa,
    findings: thFindings,
  });

  // 2. arbiter:ci-actions — Workflow/action integrity, SHA pinning, secret hygiene, non-bypass, CI-05 & GOV-PRIV-13
  const ciFindings = [];
  for (const f of files) {
    const fname = String(f.filename || "");
    const status = String(f.status || "");
    const patch = String(f.patch || "");
    if (status === "removed" && SECURITY_GUARD_PATH_RE.test(fname)) {
      ciFindings.push({
        ruleCode: "CI-01",
        evidence: `\`${fname}\` (removed)`,
        reasonEn: `Deleted mandatory Zero-Override governance/security file \`${fname}\`.`,
        reasonFa: `فایل الزامی حاکمیتی/امنیتی \`${fname}\` حذف شده است.`,
        remediationEn: `Restore \`${fname}\` from \`origin/main\` (\`git checkout origin/main -- ${fname}\`) and push a new commit.`,
        remediationFa: `فایل \`${fname}\` را از شاخه \`origin/main\` بازیابی کنید (\`git checkout origin/main -- ${fname}\`) و کامیت جدید ارسال نمایید.`,
      });
    }
    const added = extractAddedLines(patch);
    if (fname.startsWith(".github/workflows/") || fname.startsWith("actions/")) {
      for (const ln of added) {
        if (/secrets\s*:\s*inherit\b/i.test(ln)) {
          ciFindings.push({
            ruleCode: "CI-02",
            evidence: `\`${fname}\` (\`secrets: inherit\`)`,
            reasonEn: `\`${fname}\` introduces forbidden \`secrets: inherit\`.`,
            reasonFa: `فایل \`${fname}\` از الگوی ممنوع \`secrets: inherit\` استفاده کرده است.`,
            remediationEn: `Replace \`secrets: inherit\` in \`${fname}\` with explicit secret passing (e.g., \`GEMINI_API_KEY: \${{ secrets.GEMINI_API_KEY }}\`).`,
            remediationFa: `در فایل \`${fname}\` به‌جای \`secrets: inherit\`، کلیدهای مورد نیاز را به صورت صریح و کمینه پاس دهید.`,
          });
        }
        if (
          /^\s*-?\s*uses:\s*[^@\s]+@(?:main|master|v\d+(?:\.\d+)*)\b/.test(ln) &&
          !ln.includes("WORLD-OF-METARANG/ci-actions/") &&
          !ln.includes("./")
        ) {
          ciFindings.push({
            ruleCode: "CI-03",
            evidence: `\`${fname}\` (\`${ln.trim()}\`)`,
            reasonEn: `\`${fname}\` introduces unpinned 3rd-party action (40-char SHA required): \`${ln.trim()}\`.`,
            reasonFa: `در فایل \`${fname}\` اکشن شخص ثالث بدون پین ۴۰ کاراکتری Commit SHA استفاده شده است: \`${ln.trim()}\`.`,
            remediationEn: `Pin the action in \`${fname}\` to its immutable 40-character commit SHA (e.g., \`uses: owner/action@<40-hex-sha> # vX.Y.Z\`).`,
            remediationFa: `اکشن مورد نظر در \`${fname}\` را به شناسه کامیت ۴۰ کاراکتری (Commit SHA) پین کنید.`,
          });
        }
      }
    }
    const isExemptMetaFile =
      fname.endsWith(".md") ||
      TEST_FILE_RE.test(fname) ||
      fname.endsWith("arbitration-council.js") ||
      fname.endsWith("arbitration_quorum_gate.py");
    if (!isExemptMetaFile) {
      for (const ln of added) {
        for (const bp of BYPASS_PATTERNS) {
          if (bp.re.test(ln)) {
            ciFindings.push({
              ruleCode: "CI-04",
              evidence: `\`${fname}\` (\`${bp.label}\`)`,
              reasonEn: `\`${fname}\` introduces forbidden Zero-Override bypass (\`${bp.label}\`).`,
              reasonFa: `فایل \`${fname}\` حاوی الگوی ممنوع دور زدن اسکنر امنیتی (\`${bp.label}\`) است.`,
              remediationEn: `Remove \`${bp.label}\` from \`${fname}\` and fix the underlying security finding; validated org exceptions belong solely in \`WORLD-OF-METARANG/ci-actions/configs/\`.`,
              remediationFa: `عبارت \`${bp.label}\` را از \`${fname}\` حذف کرده و ریشه خطای امنیتی را اصلاح کنید (سیاست Zero-Override).`,
            });
            break;
          }
        }
      }
    }
  }
  const authContractViolations = scanPrFilesForAuthContracts(files);
  for (const av of authContractViolations) {
    ciFindings.push({
      ruleCode: "CI-05",
      evidence: `\`${av.file}\` (\`${av.ruleId}\`)`,
      reasonEn: `CI-05 (${av.ruleId}): ${av.reasonEn}`,
      reasonFa: `CI-05 (${av.ruleId}): ${av.reasonFa}`,
      remediationEn: `Resolve \`${av.ruleId}\` in \`${av.file}\` and verify with \`ci-actions/scripts/auth_contract_gate.py\`.`,
      remediationFa: `خطای قرارداد احراز هویت \`${av.ruleId}\` را در \`${av.file}\` اصلاح کنید و با \`auth_contract_gate.py\` تأیید نمایید.`,
    });
  }
  for (const pv of privilegeEscalationViolations) {
    if (pv.ruleCode === "PRIV-01" || pv.ruleCode === "PRIV-02") {
      ciFindings.push({
        ruleCode: pv.ruleCode,
        evidence: `\`${pv.file}:${pv.line}\``,
        reasonEn: `${pv.ruleCode} (GOV-PRIV-13): ${pv.message}`,
        reasonFa: `قاعده ${pv.ruleCode} (GOV-PRIV-13): اعطای دسترسی غیرمجاز ادمین/سوپرادمین یا تغییر دیتابیس حساب شهروندان در \`${pv.file}:${pv.line}\` مطلقاً ممنوع است.`,
        remediationEn: `Remove the forbidden privilege grant or user/citizen DB mutation from \`${pv.file}\` (GOV-PRIV-13 ZERO_OVERRIDE).`,
        remediationFa: `کد اعطای دسترسی ادمین یا تغییر دیتابیس شهروندان را از \`${pv.file}\` حذف نمایید (قانون عالی GOV-PRIV-13).`,
      });
    }
  }
  for (const dv of dataSovereignty.vetoes || []) {
    if (dv.ruleCode === "DATA-01" || dv.ruleCode === "DATA-02") {
      ciFindings.push({
        ruleCode: dv.ruleCode,
        evidence: `\`${dv.file}:${dv.line}\``,
        reasonEn: `${dv.ruleCode} (GOV-DATA-14): ${dv.message}`,
        reasonFa: `قاعده ${dv.ruleCode} (GOV-DATA-14): دستکاری سطح شهروندی، امتیاز/XP، دارایی دیجیتال، ارزش‌گذاری پنل مدیریت یا محتوای ثبت‌شده در \`${dv.file}:${dv.line}\` مطلقاً ممنوع است.`,
        remediationEn: `Remove the forbidden citizen/asset/valuation/content mutation from \`${dv.file}\` (GOV-DATA-14 ZERO_OVERRIDE).`,
        remediationFa: `کد تغییر سطح، دارایی، ارزش‌گذاری یا محتوای ثبت‌شده را از \`${dv.file}\` حذف نمایید.`,
      });
    }
  }
  votes.push({
    arbiter: "arbiter:ci-actions",
    domain: ARBITER_DEFINITIONS[1].domain,
    domainFa: ARBITER_DEFINITIONS[1].domainFa,
    vote: ciFindings.length ? "VETO" : "APPROVE",
    ruleCodes: ciFindings.length ? [...new Set(ciFindings.map((f) => f.ruleCode))] : ["CI-PASS"],
    evidence: ciFindings.length
      ? ciFindings.map((f) => `\`${f.ruleCode}\`: ${f.evidence}`).join("; ")
      : "`CI-PASS`: 0 workflow/SHA/Zero-Override/CI-05/GOV-PRIV-13 violations",
    reasons: ciFindings.length
      ? ciFindings.map((f) => f.reasonEn)
      : ["Workflow integrity, 40-char SHA pinning, Zero-Override, CI-05 auth contracts, and GOV-PRIV-13 verified."],
    reasonsFa: ciFindings.length
      ? ciFindings.map((f) => f.reasonFa)
      : ["سلامت ورک‌فلوها، پین ۴۰ کاراکتری، Zero-Override، قراردادهای CI-05 و قانون GOV-PRIV-13 تأیید شد."],
    findings: ciFindings,
  });

  // 3. arbiter:repo-topology-code-graph — Cross-repo contract parity, structural deletions & blast radius
  const topoFindings = [];
  const removedContracts = files
    .filter(
      (f) =>
        String(f.status || "") === "removed" &&
        (String(f.filename || "").endsWith(".proto") ||
          /^(?:abis|contracts|schema|topology)\//.test(String(f.filename || "")))
    )
    .map((f) => String(f.filename));
  if (removedContracts.length > 0) {
    const listStr = removedContracts.slice(0, 5).join(", ");
    topoFindings.push({
      ruleCode: "TOPO-01",
      evidence: removedContracts.slice(0, 5).map((fn) => `\`${fn}\` (removed)`).join(", "),
      reasonEn: `Undefined structural deletion of contract/schema file(s): ${listStr}.`,
      reasonFa: `حذف ساختاری فایل(های) قرارداد/اسکیما بدون هماهنگی توپولوژی شناسایی شد: ${listStr}.`,
      remediationEn: `Restore deleted contract/schema files (${listStr}) or execute a coordinated atomic-lock migration across \`shared-contracts\`, \`shared-sdk\`, and \`repo-topology\`.`,
      remediationFa: `فایل(های) حذف‌شده قرارداد/اسکیما را بازیابی کنید یا مهاجرت اتمیک هم‌زمان در مخازن قفل‌اتمیک (\`shared-contracts\` / \`shared-sdk\`) ثبت نمایید.`,
    });
  }
  if (CRITICAL_CONTRACT_REPOS.has(repo) && !isBot) {
    const touchedContractFiles = files
      .filter((f) => /\.(?:proto|json|ts)$/.test(String(f.filename || "")))
      .map((f) => String(f.filename));
    const hasBlastNote = /blast|parity|shared-sdk|shared-contracts|atomic|sync/i.test(`${prTitle}\n${prBody}`);
    if (touchedContractFiles.length > 0 && !hasBlastNote) {
      topoFindings.push({
        ruleCode: "TOPO-02",
        evidence: `${repo}: ${touchedContractFiles.slice(0, 4).map((fn) => `\`${fn}\``).join(", ")}`,
        reasonEn: `Contract-plane repo \`${repo}\` modified contract artifacts without documenting cross-repo parity / blast-radius impact.`,
        reasonFa: `مخزن قراردادی \`${repo}\` فایل‌های قرارداد را بدون مستندسازی تأثیر شعاع انفجار و تطابق میان‌مخزنی تغییر داده است.`,
        remediationEn: "Document cross-repo parity & blast-radius impact in the PR description (referencing downstream consumers such as `shared-sdk` / `shared-contracts`) and verify via `code-graph`.",
        remediationFa: "گزارش شعاع انفجار (Blast Radius) و وضعیت همگام‌سازی میان‌مخزنی (`shared-contracts` / `shared-sdk`) را در توضیحات PR ثبت کنید.",
      });
    }
  }
  const algoEval = evaluateAlgorithmImpact({
    repo,
    files,
    algorithmRegistry: context.algorithmRegistry || null,
    isBot,
  });
  for (const vf of algoEval.vetoFindings) {
    topoFindings.push(vf);
  }
  const topoHasImpacts = algoEval.impacts.length > 0;
  votes.push({
    arbiter: "arbiter:repo-topology-code-graph",
    domain: ARBITER_DEFINITIONS[2].domain,
    domainFa: ARBITER_DEFINITIONS[2].domainFa,
    vote: topoFindings.length ? "VETO" : "APPROVE",
    ruleCodes: topoFindings.length
      ? [...new Set(topoFindings.map((f) => f.ruleCode))]
      : topoHasImpacts
        ? ["CG-ALGO-01", "TOPO-PASS"]
        : ["TOPO-PASS"],
    evidence: topoFindings.length
      ? topoFindings.map((f) => `\`${f.ruleCode}\`: ${f.evidence}`).join("; ")
      : topoHasImpacts
        ? `\`CG-ALGO-01\`: ${algoEval.impacts.map((i) => `\`${i.algoId}\``).join(", ")} · auto-sync queued`
        : `\`TOPO-PASS\`: ${files.length} file(s) · 0 contract/schema breaks`,
    reasons: topoFindings.length
      ? topoFindings.map((f) => f.reasonEn)
      : topoHasImpacts
        ? algoEval.advisoryReasonsEn
        : ["Cross-repo contract parity and blast-radius invariants preserved."],
    reasonsFa: topoFindings.length
      ? topoFindings.map((f) => f.reasonFa)
      : topoHasImpacts
        ? algoEval.advisoryReasonsFa
        : ["تطابق قراردادهای میان‌مخزنی و ایمنی شعاع انفجار بدون حذف ساختاری حفظ شده است."],
    findings: topoFindings,
  });

  // 4. arbiter:audit-engine — 10-layer stability regression, bugfix test guard & AUD-05 Stage k6 evidence
  const auditFindings = [];
  const removedTests = files
    .filter((f) => String(f.status || "") === "removed" && TEST_FILE_RE.test(String(f.filename || "")))
    .map((f) => String(f.filename));
  if (removedTests.length > 0) {
    const listStr = removedTests.slice(0, 5).join(", ");
    auditFindings.push({
      ruleCode: "AUD-01",
      evidence: removedTests.slice(0, 5).map((fn) => `\`${fn}\` (removed)`).join(", "),
      reasonEn: `Stability degradation risk: deleted automated test file(s): ${listStr}.`,
      reasonFa: `ریسک افت پایداری: فایل(های) تست خودکار حذف شده‌اند: ${listStr}.`,
      remediationEn: `Restore deleted test file(s) (${listStr}) or replace them with equivalent/stronger test coverage in the same PR.`,
      remediationFa: `فایل(های) تست حذف‌شده را بازگردانید یا پوشش تست معادل و قوی‌تر در همین PR اضافه کنید.`,
    });
  }
  const netTestDeletions = files
    .filter((f) => TEST_FILE_RE.test(String(f.filename || "")))
    .reduce((acc, f) => acc + Math.max(0, Number(f.deletions || 0) - Number(f.additions || 0)), 0);
  if (netTestDeletions >= 40 && !/refactor|replace|consolidat/i.test(`${prTitle}\n${prBody}`)) {
    auditFindings.push({
      ruleCode: "AUD-02",
      evidence: `Net test deletions: -${netTestDeletions} lines`,
      reasonEn: `High net test deletion (${netTestDeletions} lines) without documented test replacement rationale.`,
      reasonFa: `حذف خالص بالای خطوط تست (${netTestDeletions} خط) بدون توضیح مستند جایگزینی تست‌ها.`,
      remediationEn: "Document the test refactor/replacement rationale in the PR description and ensure total test coverage does not regress.",
      remediationFa: "دلیل بازآرایی/جایگزینی تست‌ها را در متن PR مستند کرده و از حفظ پوشش تست اطمینان حاصل کنید.",
    });
  }
  for (const f of files) {
    const fname = String(f.filename || "");
    if (String(f.status || "").trim().toLowerCase() !== "removed" && (/\.py[co]$/i.test(fname) || fname.replace(/\\/g, "/").includes("__pycache__/"))) {
      auditFindings.push({
        ruleCode: "AUD-03",
        evidence: `\`${fname}\``,
        reasonEn: `Committed compiled Python artifact detected: \`${fname}\`.`,
        reasonFa: `فایل بایت‌کد کامپایل‌شده پایتون (\`${fname}\`) در گیت کامیت شده است.`,
        remediationEn: `Remove compiled bytecode (\`git rm -r --cached __pycache__ && git rm --cached ${fname}\`), verify \`.gitignore\`, and push a clean commit.`,
        remediationFa: `فایل بایت‌کد را از گیت حذف کنید (\`git rm --cached ${fname}\`) و در \`.gitignore\` مسدود نمایید.`,
      });
    }
  }
  if (!isBot && isBugfixPr && modifiedRuntimeFiles.length > 0 && touchedTestFiles.length === 0) {
    const sampleRuntime = modifiedRuntimeFiles.slice(0, 5).join(", ");
    auditFindings.push({
      ruleCode: "AUD-04",
      evidence: modifiedRuntimeFiles.slice(0, 5).map((fn) => `\`${fn}\``).join(", "),
      reasonEn: `Bugfix PR modifies runtime code (${sampleRuntime}) without adding or updating a regression test file (\`*test*\`, \`*spec*\`, \`tests/**\`, \`__tests__/**\`). Add a regression test before merge.`,
      reasonFa: `این PR رفع خطا کد اجرایی (${sampleRuntime}) را بدون افزودن یا به‌روزرسانی تست رگرسیون تغییر داده است؛ پیش از ادغام، افزودن تست رگرسیون الزامی است.`,
      remediationEn: "Add or update a deterministic regression test file matching `*test*`, `*spec*`, `tests/**`, or `__tests__/**` covering the fixed bug, run the repository test suite locally, and push a new commit.",
      remediationFa: "یک فایل تست رگرسیون (`*test*`، `*spec*` یا درون پوشه `tests/` / `__tests__/`) برای پوشش باگ رفع‌شده اضافه کنید، تست‌های محلی را پاس کرده و کامیت جدید بفرستید.",
    });
  }

  // AUD-05 (GOV-STAGE-11): Stage CI + Grafana k6 evidence required on official stage-to-main promotions
  if (isOfficialPromotion && dokployStageEnabled) {
    const k6Evidence = extractStageK6Evidence(prBody, prComments);
    const hasExplicitStageCi = context.stageCiVerified !== undefined || context.stage_ci_verified !== undefined;
    const stageCiOk = hasExplicitStageCi
      ? Boolean(context.stageCiVerified ?? context.stage_ci_verified)
      : Boolean(k6Evidence && k6Evidence.stage_ci_passed === true);
    const aud05Reasons = [];
    if (!stageCiOk) aud05Reasons.push(`Stage CI on \`${stageBranch}\` is not verified green`);
    if (!k6Evidence) {
      aud05Reasons.push("missing `<!-- METARANG-STAGE-K6-EVIDENCE {...} -->` payload");
    } else {
      if (k6Evidence.thresholds_passed !== true) aud05Reasons.push("`thresholds_passed` is not `true`");
      if (k6Evidence.unexpected_403 !== 0) aud05Reasons.push(`\`unexpected_403\` must be \`0\` (got \`${k6Evidence.unexpected_403}\`)`);
      if (k6Evidence.unexpected_5xx !== 0) aud05Reasons.push(`\`unexpected_5xx\` must be \`0\` (got \`${k6Evidence.unexpected_5xx}\`)`);
      if (!isValidWorkflowRunId(k6Evidence.workflow_run_id)) {
        aud05Reasons.push("missing valid `workflow_run_id` in trusted bot k6 evidence");
      }
      const expectedSha = prHeadRef.toLowerCase() === stageBranch.toLowerCase()
        ? (stageHeadSha || headSha)
        : headSha;
      const evSha = String(k6Evidence.staging_sha || k6Evidence.head_sha || k6Evidence.sha || "");
      if (expectedSha && !shasMatch(evSha, expectedSha)) {
        aud05Reasons.push(`evidence SHA \`${evSha || "MISSING"}\` does not match expected promotion SHA \`${expectedSha.slice(0, 12)}\``);
      }
    }
    if (aud05Reasons.length > 0) {
      auditFindings.push({
        ruleCode: "AUD-05",
        evidence: aud05Reasons.join("; "),
        reasonEn: `AUD-05 (GOV-STAGE-11): Official stage-to-main promotion blocked — ${aud05Reasons.join("; ")}.`,
        reasonFa: `قاعده AUD-05 (GOV-STAGE-11): ارتقای رسمی به \`main\` مسدود شد — شواهد معتبر Stage CI و \`METARANG-STAGE-K6-EVIDENCE\` کامل نیست.`,
        remediationEn: "Run `audit-engine/.github/workflows/stage-k6-auth-audit.yml` against Dokploy staging for the matching commit SHA and ensure `thresholds_passed: true`, `unexpected_403: 0`, and `unexpected_5xx: 0`.",
        remediationFa: "ورک‌فلو `stage-k6-auth-audit.yml` در `audit-engine` را روی محیط Staging برای همین Commit SHA اجرا کنید تا نشانگر `METARANG-STAGE-K6-EVIDENCE` بدون خطای 403/5xx ثبت شود.",
      });
    }
  }

  // AE-MOD-01..04 (GOV-MODULAR-07): Modular LOC ceilings, anti-hardcode, isolation & Sheets vm simulator
  const aeModFindings = evaluateAeModRules(files, {
    isBot,
    sheetsSimulatorPassed: context.sheetsSimulatorPassed ?? context.sheets_simulator_passed,
  });
  for (const finding of aeModFindings) {
    auditFindings.push(finding);
  }

  votes.push({
    arbiter: "arbiter:audit-engine",
    domain: ARBITER_DEFINITIONS[3].domain,
    domainFa: ARBITER_DEFINITIONS[3].domainFa,
    vote: auditFindings.length ? "VETO" : "APPROVE",
    ruleCodes: auditFindings.length ? [...new Set(auditFindings.map((f) => f.ruleCode))] : ["AUD-PASS"],
    evidence: auditFindings.length
      ? auditFindings.map((f) => `\`${f.ruleCode}\`: ${f.evidence}`).join("; ")
      : `\`AUD-PASS\`: ${touchedTestFiles.length} test file(s) touched · 0 regressions`,
    reasons: auditFindings.length
      ? auditFindings.map((f) => f.reasonEn)
      : ["Zero stability regression, test/guard deletion, binary artifact, or Stage k6 risk detected."],
    reasonsFa: auditFindings.length
      ? auditFindings.map((f) => f.reasonFa)
      : ["هیچ افت پایداری، حذف تست/گارد امنیتی، بایت‌کد ممنوع یا نقص شواهد Stage k6 شناسایی نشد."],
    findings: auditFindings,
  });

  // 5. arbiter:executive-specs-docs — Constitutional charter & monotonic METARANG-DOC-REV anti-downgrade
  const docsFindings = [];
  for (const [fp, baseRev] of Object.entries(baseDocRevs)) {
    const headRev = String(headDocRevs[fp] || "");
    if (baseRev && (!headRev || headRev < baseRev)) {
      docsFindings.push({
        ruleCode: "DOC-01",
        evidence: `\`${fp}\` (head=\`${headRev || "MISSING"}\` < base=\`${baseRev}\`)`,
        reasonEn: `Monotonic \`METARANG-DOC-REV\` downgrade on \`${fp}\` (head=\`${headRev || "MISSING"}\` < base=\`${baseRev}\`).`,
        reasonFa: `بازگشت به عقب (Downgrade) مهر یکنواخت \`METARANG-DOC-REV\` در \`${fp}\` (نسخه PR: \`${headRev || "MISSING"}\` < پایه: \`${baseRev}\`).`,
        remediationEn: `Rebase onto latest \`origin/main\` (\`git fetch origin && git rebase origin/main\`) and preserve or bump the \`METARANG-DOC-REV\` timestamp in \`${fp}\`.`,
        remediationFa: `شاخه را روی آخرین \`origin/main\` بازپایه کرده و مهر \`METARANG-DOC-REV\` در \`${fp}\` را حفظ یا به‌روزرسانی کنید.`,
      });
    }
  }
  for (const f of files) {
    const fname = String(f.filename || "");
    if (fname === "LICENSE" && String(f.status || "") === "removed") {
      docsFindings.push({
        ruleCode: "DOC-02",
        evidence: "`LICENSE` (removed)",
        reasonEn: "Constitutional GNU AGPL-3.0 `LICENSE` file cannot be removed.",
        reasonFa: "حذف فایل قانون اساسی مجوز GNU AGPL-3.0 (`LICENSE`) مطلقاً ممنوع است.",
        remediationEn: "Restore `LICENSE` from `origin/main` (`git checkout origin/main -- LICENSE`) and push a new commit.",
        remediationFa: "فایل `LICENSE` را از `origin/main` بازیابی کنید (`git checkout origin/main -- LICENSE`).",
      });
    }
    if (/(?:^|\/)README(?:\.[a-z]{2,5})?\.md$/i.test(fname)) {
      const removedRevs = extractRemovedLines(f.patch).map((l) => l.match(DOC_REV_RE)?.[1]).filter(Boolean);
      const addedRevs = extractAddedLines(f.patch).map((l) => l.match(DOC_REV_RE)?.[1]).filter(Boolean);
      if (removedRevs.length > 0) {
        const maxRemoved = removedRevs.sort().at(-1);
        const maxAdded = addedRevs.sort().at(-1) || "";
        if (!maxAdded || maxAdded < maxRemoved) {
          docsFindings.push({
            ruleCode: "DOC-03",
            evidence: `\`${fname}\` (removed \`${maxRemoved}\`)`,
            reasonEn: `Patch downgrades or removes \`METARANG-DOC-REV\` in \`${fname}\` (removed \`${maxRemoved}\`).`,
            reasonFa: `تغییرات فایل \`${fname}\` باعث حذف یا کاهش نسخه مهر \`METARANG-DOC-REV\` (\`${maxRemoved}\`) شده است.`,
            remediationEn: `Preserve or advance the \`<!-- METARANG-DOC-REV: ... -->\` stamp in \`${fname}\` above \`${maxRemoved}\` (rebase onto \`origin/main\` if branch is behind).`,
            remediationFa: `مهر \`<!-- METARANG-DOC-REV: ... -->\` در \`${fname}\` را حفظ یا به تاریخی جدیدتر از \`${maxRemoved}\` ارتقا دهید.`,
          });
        }
      }
    }
  }
  votes.push({
    arbiter: "arbiter:executive-specs-docs",
    domain: ARBITER_DEFINITIONS[4].domain,
    domainFa: ARBITER_DEFINITIONS[4].domainFa,
    vote: docsFindings.length ? "VETO" : "APPROVE",
    ruleCodes: docsFindings.length ? [...new Set(docsFindings.map((f) => f.ruleCode))] : ["DOC-PASS"],
    evidence: docsFindings.length
      ? docsFindings.map((f) => `\`${f.ruleCode}\`: ${f.evidence}`).join("; ")
      : "`DOC-PASS`: LICENSE & monotonic METARANG-DOC-REV intact",
    reasons: docsFindings.length
      ? docsFindings.map((f) => f.reasonEn)
      : ["Constitutional charter and monotonic METARANG-DOC-REV preserved."],
    reasonsFa: docsFindings.length
      ? docsFindings.map((f) => f.reasonFa)
      : ["منشور حاکمیتی، مجوز AGPL-3.0 و یکنواختی صعودی METARANG-DOC-REV حفظ شده است."],
    findings: docsFindings,
  });

  // 6+. Dynamic Downstream Consumer Arbiters (`arbiter:consumer:<repo>`)
  const consumerEval = evaluateCrossRepoConsumerArbiters({
    repo,
    prNumber,
    prTitle,
    prBody,
    files,
    companionPrs: context.companionPrs || context.companion_prs || {},
    consumerGraph: context.consumerGraph || null,
    topologyEdgesDoc: context.topologyEdgesDoc || null,
    impactedConsumers: context.impactedConsumers || null,
  });
  for (const cv of consumerEval.votes) {
    votes.push(cv);
  }

  const vetoArbiters = votes.filter((v) => v.vote === "VETO").map((v) => v.arbiter);
  const approvedCount = votes.filter((v) => v.vote === "APPROVE").length;
  const totalArbiters = votes.length;
  const verdict = vetoArbiters.length > 0 ? "VETO" : "APPROVE";
  const allVetoReasons = votes
    .filter((v) => v.vote === "VETO")
    .flatMap((v) => v.reasons.map((r) => `[${v.arbiter}] ${r}`));
  const allVetoFindings = votes
    .filter((v) => v.vote === "VETO")
    .flatMap((v) =>
      v.findings.map((finding) => ({
        arbiter: v.arbiter,
        ...finding,
      }))
    );

  const legacyMarker = verdict === "VETO" ? "<!-- METARANG-ARBITRATION-VETO -->" : "<!-- METARANG-ARBITRATION-APPROVED -->";
  const boxMarker = buildArbitrationBoxMarker({
    repo,
    prNumber,
    headSha,
    evaluationKind,
    verdict,
  });

  const headerLine =
    verdict === "VETO"
      ? "### ⛔ وتوی شورای داوری حاکمیتی — توقف ادغام | Governance Arbitration VETO — Merge Blocked"
      : totalArbiters > 5
        ? `### ✅ تأیید اجماع شورای داوری و داوران مصرف‌کننده (${approvedCount}/${totalArbiters}) | Governance & Consumer Arbitration Approved`
        : "### ✅ تأیید اجماع شورای داوری حاکمیتی (۵/۵) | Governance Arbitration Quorum Approved";

  const taskUidDisplay = resolvedTaskUid
    ? `\`${resolvedTaskUid}\`${autoBoundMaintUid ? " *(Auto-Bound Dependabot Maintenance)*" : ""}`
    : "`N/A (Automated / Unlinked)`";

  const voteRows = votes
    .map((v) => {
      const verdictCell = v.vote === "VETO" ? "⛔ `VETO` (وتو)" : "✅ `APPROVE` (تأیید)";
      const bilingualDesc = `**FA:** ${v.reasonsFa.join(" ")}<br>**EN:** ${v.reasons.join(" ")}`;
      return `| \`${v.arbiter}\` | ${verdictCell} | ${escapeTableCell(v.evidence)} | ${escapeTableCell(bilingualDesc)} |`;
    })
    .join("\n");

  const metaLines = [
    `- **Commit SHA / کامیت ارزیابی‌شده:** \`${shortSha}\`${headSha ? ` (\`${headSha}\`)` : ""}`,
    `- **Evaluated At / زمان ارزیابی (UTC):** \`${evaluatedAt}\``,
    `- **Task-UID / شناسه تسک:** ${taskUidDisplay}`,
    `- **Check Run:** \`${ARBITRATION_CHECK_NAME}\` · **Quorum Tally / نتیجه اجماع:** \`${approvedCount}/${totalArbiters} APPROVE\` · \`${vetoArbiters.length}/${totalArbiters} VETO\``,
  ];
  if (th04Lease.status !== "ISOLATED") {
    metaLines.push(
      `- **TH-04 Merge Lease / وضعیت صف ادغام:** \`${th04Lease.status}\` · **Active Lease-Holder:** \`PR #${th04Lease.leaseHolderPr}\``
    );
  }
  if (consumerEval.lockstepStatus !== "NOT_APPLICABLE") {
    metaLines.push(
      `- **Cross-Repo Lockstep / هماهنگی مصرف‌کنندگان:** \`${consumerEval.lockstepStatus}\` · **Lockstep-Group-UID:** \`${consumerEval.lockstepGroupUid}\``
    );
  }
  metaLines.push(
    verdict === "VETO"
      ? `- **Merge Enforcement / وضعیت ادغام:** ⛔ **مسدودشده (BLOCKED)** — وتو توسط ${vetoArbiters.map((a) => `\`${a}\``).join("، ")}`
      : `- **Merge Enforcement / وضعیت ادغام:** ✅ **آزاد برای ادغام (CLEARED)** — تأیید کامل ${approvedCount}/${totalArbiters} داور بدون وتو`
  );

  const sections = [
    legacyMarker,
    boxMarker,
    headerLine,
    "",
    ...metaLines,
    "",
    "| داور / Arbiter | رأی / Verdict | کد قانون و شواهد فایل / Rule & File Evidence | شرح دوزبانه (فارسی + English) |",
    "| :--- | :---: | :--- | :--- |",
    voteRows,
  ];

  const algoNoticeLines = formatAlgorithmImpactNoticeMarkdown(algoEval.impacts);
  if (algoNoticeLines.length > 0) {
    sections.push(...algoNoticeLines);
  }

  if (allVetoFindings.length > 0) {
    sections.push(
      "",
      "#### 🛠️ علت دقیق وتو و راهنمای رفع (فارسی + English Remediation Guide)",
      ""
    );
    allVetoFindings.forEach((f, idx) => {
      sections.push(
        `${idx + 1}. **\`${f.ruleCode}\` — \`${f.arbiter}\`** (${f.evidence})`,
        `   - **علت وتو (فارسی):** ${f.reasonFa}`,
        `   - **Veto Cause (English):** ${f.reasonEn}`,
        `   - **راهنمای رفع (فارسی):** ${f.remediationFa}`,
        `   - **Remediation Steps (English):** ${f.remediationEn}`
      );
    });
  }

  sections.push(
    "",
    `> 🕒 *Append-Only Chronological Governance Log · کامیت جدید روی این PR یک باکس گزارش مستقل و تاریخ‌دار در انتهای تایم‌لاین اضافه می‌کند و باکس‌های قبلی هرگز ویرایش (\`PATCH\`) نمی‌شوند.*`
  );

  const summaryMarkdown = sections.join("\n");

  const failedRuleCodes = [...new Set(allVetoFindings.map((f) => String(f.ruleCode || "").trim()).filter(Boolean))].sort();
  const blockingLeasePrs = (th04Lease.activeBlockers || [])
    .map((b) => `PR#${b.prNumber}`)
    .sort();

  return {
    checkName: ARBITRATION_CHECK_NAME,
    verdict,
    approvedCount,
    vetoCount: vetoArbiters.length,
    totalArbiters,
    vetoArbiters,
    allVetoReasons,
    allVetoFindings,
    failedRuleCodes,
    blockingLeasePrs,
    baseRef: prBaseRef,
    privilegeEscalationViolations,
    dataSovereignty,
    algorithmImpacts: algoEval.impacts,
    votes,
    headSha,
    shortSha,
    evaluatedAt,
    taskUid: resolvedTaskUid,
    autoBoundMaintUid,
    th04Lease,
    lockstepStatus: consumerEval.lockstepStatus,
    lockstepGroupUid: consumerEval.lockstepGroupUid,
    requiredSyncIssues: consumerEval.requiredSyncIssues,
    evaluationKind,
    dedupKey: buildArbitrationDedupKey({ repo, prNumber, headSha, evaluationKind }),
    boxMarker,
    summaryMarkdown,
  };
}

async function ensureRepoLabelExists(env, helpers, repoSlug, labelName) {
  const org = env.GITHUB_ORG || "WORLD-OF-METARANG";
  const style = ARBITRATION_LABEL_STYLES[labelName] || getLabelStyle(labelName);
  try {
    await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/labels`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: labelName,
        color: style.color,
        description: style.description.slice(0, 100),
      }),
    });
  } catch {
    // 422 already_exists is harmless
  }
}

async function detectSameShaAlreadyPosted(env, helpers, { org, repoSlug, prNumber, headSha, evaluationKind, dedupKey, verdict = "" }) {
  if (!headSha) return false;
  const scopedKey = verdict ? `${dedupKey}:${String(verdict).trim().toUpperCase()}` : dedupKey;
  if (SEEN_ARBITRATION_DELIVERIES.has(scopedKey)) {
    return true;
  }

  const target = { repo: repoSlug, prNumber, headSha, evaluationKind, verdict };
  try {
    const existingReviews = await helpers.ghFetch(
      env,
      `/repos/${org}/${repoSlug}/pulls/${prNumber}/reviews?per_page=100`
    );
    if (Array.isArray(existingReviews) && hasMatchingSameShaArbitrationBox(existingReviews, target)) {
      recordSeenArbitrationKey(scopedKey);
      return true;
    }
  } catch {
    // Ignore read-only check failure and fall through safely
  }

  try {
    const existingComments = await helpers.ghFetch(
      env,
      `/repos/${org}/${repoSlug}/issues/${prNumber}/comments?per_page=100`
    );
    if (Array.isArray(existingComments) && hasMatchingSameShaArbitrationBox(existingComments, target)) {
      recordSeenArbitrationKey(scopedKey);
      return true;
    }
  } catch {
    // Ignore read-only check failure and fall through safely
  }

  return false;
}

export async function runPullRequestArbitration(env, payload, helpers, options = {}) {
  const pr = payload?.pull_request;
  const repoSlug = String(payload?.repository?.name || "").trim();
  if (!pr || !repoSlug) {
    return { ok: false, reason: "MISSING_PR_OR_REPO" };
  }

  const org = env.GITHUB_ORG || "WORLD-OF-METARANG";
  const prNumber = Number(pr.number);
  const headSha = String(pr.head?.sha || "").trim();
  const evaluationKind = String(options.evaluationKind || DEFAULT_EVALUATION_KIND).trim();
  const evaluatedAt = String(options.evaluatedAt || new Date().toISOString());
  const prAuthor = String(pr.user?.login || "").trim();
  const prAuthorId = pr.user?.id ?? null;
  const prAuthorType = String(pr.user?.type || "").trim();
  const prLabelsRaw = (pr.labels || []).map((l) => String(typeof l === "string" ? l : l?.name || "").trim().toLowerCase());
  const isDependabotInitial = isDependabotPullRequest({
    author: prAuthor,
    headRef: pr.head?.ref || "",
    authorId: prAuthorId,
    authorType: prAuthorType,
  });
  const isTrustedAutoMerge =
    prLabelsRaw.includes("automation:auto-merge") &&
    TRUSTED_AUTOMERGE_ACTORS.has(prAuthor.toLowerCase());
  const isBotAuthor =
    prAuthorType === "Bot" ||
    isDependabotInitial ||
    isTrustedAutoMerge ||
    TRUSTED_AUTOMERGE_ACTORS.has(prAuthor.toLowerCase());

  // 1. Load repo registry & live topology edges (optional, falls back gracefully)
  let repoRegistry = options.repoRegistry || null;
  if (!repoRegistry && typeof helpers.getRepoFile === "function") {
    try {
      const regFile = await helpers.getRepoFile(
        env,
        env.HUB_REPO || "task-hub",
        "schema/repo-registry.json",
        env.HUB_BRANCH || "main"
      );
      repoRegistry = JSON.parse(regFile.text);
    } catch {
      repoRegistry = { repositories: [] };
    }
  }

  let topologyEdgesDoc = options.topologyEdgesDoc || null;
  if (!topologyEdgesDoc && typeof helpers.getRepoFile === "function") {
    try {
      const edgesFile = await helpers.getRepoFile(env, "repo-topology", "topology/edges.json", "main");
      topologyEdgesDoc = JSON.parse(edgesFile.text);
    } catch {
      topologyEdgesDoc = null;
    }
  }

  // 2. Auto-populate PR metadata (taxonomy labels + author assignee if unassigned)
  const metaPlan = inferPrTaxonomyMetadata(pr, repoSlug, repoRegistry);
  for (const lbl of metaPlan.labelsToAdd) {
    await ensureRepoLabelExists(env, helpers, repoSlug, lbl);
  }
  if (metaPlan.labelsToAdd.length > 0) {
    await helpers
      .ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/labels`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ labels: metaPlan.labelsToAdd }),
      })
      .catch(() => {});
  }
  if (metaPlan.assigneesToAdd.length > 0) {
    await helpers
      .ghFetch(env, `/repos/${org}/${repoSlug}/assignees` ? `/repos/${org}/${repoSlug}/issues/${prNumber}/assignees` : "", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ assignees: metaPlan.assigneesToAdd }),
      })
      .catch(() => {});
  }

  // 3. Gather PR changed files and detect concurrent open-PR file overlaps (with full metadata for Priority-Lease)
  let files = Array.isArray(options.files) ? options.files : [];
  if (!Array.isArray(options.files)) {
    try {
      const fetchedFiles = await helpers.ghFetch(
        env,
        `/repos/${org}/${repoSlug}/pulls/${prNumber}/files?per_page=100`
      );
      if (Array.isArray(fetchedFiles)) files = fetchedFiles;
    } catch {
      files = [];
    }
  }

  let concurrentOverlaps = Array.isArray(options.concurrentOverlaps) ? options.concurrentOverlaps : [];
  if (!Array.isArray(options.concurrentOverlaps) && files.length > 0) {
    const myFiles = new Set(
      files
        .map((f) => String(f.filename || ""))
        .filter((fn) => fn && !fn.startsWith("ledger/") && !fn.startsWith("contributors/"))
    );
    if (myFiles.size > 0) {
      try {
        const openPrs = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls?state=open&per_page=20`);
        if (Array.isArray(openPrs)) {
          for (const other of openPrs) {
            if (!other?.number || Number(other.number) === prNumber) continue;
            try {
              const otherFiles = await helpers.ghFetch(
                env,
                `/repos/${org}/${repoSlug}/pulls/${other.number}/files?per_page=100`
              );
              const shared = (Array.isArray(otherFiles) ? otherFiles : [])
                .map((f) => String(f.filename || ""))
                .filter((fn) => myFiles.has(fn));
              if (shared.length > 0) {
                const otherLogin = String(other.user?.login || "");
                const otherDep = isDependabotPullRequest({
                  author: otherLogin,
                  headRef: other.head?.ref || "",
                  authorId: other.user?.id ?? null,
                  authorType: String(other.user?.type || ""),
                  changedFiles: shared,
                });
                let otherCiFailing = false;
                if (otherDep && other.head?.sha) {
                  try {
                    const otherChecks = await helpers.ghFetch(
                      env,
                      `/repos/${org}/${repoSlug}/commits/${other.head.sha}/check-runs?per_page=50`
                    );
                    const otherRuns = Array.isArray(otherChecks?.check_runs) ? otherChecks.check_runs : [];
                    otherCiFailing = otherRuns.some(
                      (r) =>
                        r.status === "completed" &&
                        r.name !== ARBITRATION_CHECK_NAME &&
                        FAILING_CI_CONCLUSIONS.has(String(r.conclusion || "").toLowerCase())
                    );
                  } catch (checkErr) {
                    console.warn(`Dependabot check-run lookup warning for ${repoSlug}#${other.number}: ${checkErr?.message || checkErr}`);
                  }
                }
                concurrentOverlaps.push({
                  prNumber: other.number,
                  title: other.title || "",
                  body: other.body || "",
                  author: otherLogin,
                  authorId: other.user?.id ?? null,
                  authorType: String(other.user?.type || ""),
                  headRef: other.head?.ref || "",
                  baseRef: other.base?.ref || "",
                  labels: (other.labels || []).map((l) => (typeof l === "string" ? l : l?.name)).filter(Boolean),
                  updatedAt: other.updated_at || "",
                  draft: Boolean(other.draft),
                  ciFailing: otherCiFailing,
                  isBot: other.user?.type === "Bot" || otherDep || TRUSTED_AUTOMERGE_ACTORS.has(otherLogin.toLowerCase()),
                  isDependabot: otherDep,
                  files: shared,
                });
              }
            } catch (ovErr) {
              console.warn(`Overlap inspection skipped for ${repoSlug}#${other.number}:`, ovErr?.message || ovErr);
            }
          }
        }
      } catch (listErr) {
        console.warn(`Open PR overlap list skipped for ${repoSlug}:`, listErr?.message || listErr);
      }
    }
  }

  // 3b. Pre-check companion PR statuses for impacted consumers when breaking contract surfaces exist
  const consumerGraph = options.consumerGraph || mergeTopologyEdgesIntoGraph(topologyEdgesDoc);
  let companionPrs = options.companionPrs || null;
  if (!companionPrs && Array.isArray(consumerGraph[repoSlug]) && consumerGraph[repoSlug].length > 0) {
    const preEval = evaluateCrossRepoConsumerArbiters({
      repo: repoSlug,
      prNumber,
      prTitle: pr.title || "",
      prBody: pr.body || "",
      files,
      consumerGraph,
      impactedConsumers: options.impactedConsumers || null,
    });
    if (preEval.analysis.hasBreakingChanges && !preEval.analysis.hasBackwardCompatAdapter) {
      const targetConsumers = preEval.requiredSyncIssues.map((s) => s.consumerRepo);
      companionPrs = await fetchCompanionPrStatuses(env, helpers, {
        org,
        upstreamRepo: repoSlug,
        prNumber,
        consumers: targetConsumers,
      });
    }
  }

  // 3c. Resolve Dokploy stage config & AUD-05 promotion evidence when applicable
  const repoEntry = (Array.isArray(repoRegistry?.repositories) ? repoRegistry.repositories : []).find(
    (r) => String(r.name || r.repo_slug || "").toLowerCase() === repoSlug.toLowerCase()
  ) || null;
  const dokployStageEnabled =
    options.dokployStageEnabled !== undefined
      ? Boolean(options.dokployStageEnabled)
      : Boolean(repoEntry?.dokploy_stage_enabled);
  const stageBranch = String(options.stageBranch || repoEntry?.stage_branch || "staging").trim() || "staging";
  const prBaseRef = String(pr.base?.ref || "").trim();
  const prHeadRef = String(pr.head?.ref || "").trim();
  const prLabelNames = (pr.labels || []).map((l) => (typeof l === "string" ? l : l?.name)).filter(Boolean);
  const isPromoCandidate =
    dokployStageEnabled &&
    isOfficialStagePromotionPr({
      baseRef: prBaseRef,
      headRef: prHeadRef,
      labels: prLabelNames,
      stageBranch,
    });

  let prComments = Array.isArray(options.prComments) ? options.prComments : [];
  let stageHeadSha = String(options.stageHeadSha || "");
  let stageCiVerified = options.stageCiVerified;
  if (isPromoCandidate) {
    if (!Array.isArray(options.prComments)) {
      try {
        const fetchedComments = await helpers.ghFetch(
          env,
          `/repos/${org}/${repoSlug}/issues/${prNumber}/comments?per_page=100`
        );
        if (Array.isArray(fetchedComments)) prComments = fetchedComments;
      } catch (cmtErr) {
        console.warn(`AUD-05 comments fetch warning for ${repoSlug}#${prNumber}:`, cmtErr?.message || cmtErr);
      }
    }
    if (!stageHeadSha) {
      try {
        const refData = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/git/ref/heads/${stageBranch}`);
        stageHeadSha = String(refData?.object?.sha || "");
      } catch (refErr) {
        console.warn(`Stage ref lookup warning for ${repoSlug}/${stageBranch}:`, refErr?.message || refErr);
      }
    }
    if (stageCiVerified === undefined) {
      const shaToCheck = prHeadRef.toLowerCase() === stageBranch.toLowerCase()
        ? (stageHeadSha || headSha)
        : headSha;
      stageCiVerified = false;
      if (shaToCheck) {
        try {
          const checksData = await helpers.ghFetch(
            env,
            `/repos/${org}/${repoSlug}/commits/${shaToCheck}/check-runs?per_page=100`
          );
          const runs = Array.isArray(checksData?.check_runs) ? checksData.check_runs : [];
          const completed = runs.filter(
            (r) => r.status === "completed" && r.name !== ARBITRATION_CHECK_NAME
          );
          const hasFailed = completed.some(
            (r) => !["success", "skipped", "neutral"].includes(String(r.conclusion || ""))
          );
          stageCiVerified = completed.length > 0 && !hasFailed;
        } catch (chkErr) {
          console.warn(`Stage check-runs lookup warning for ${repoSlug}@${shaToCheck}:`, chkErr?.message || chkErr);
        }
      }
    }
  }

  // 3d. GAP-GOV-006: Live check-run inspection for AE-SIM-04 when PR touches .gs or master-sheet-contract.json
  let sheetsSimulatorPassed = options.sheetsSimulatorPassed ?? options.sheets_simulator_passed;
  const touchesGsOrContract = files.some((f) => {
    const fn = String(f?.filename || "").toLowerCase();
    return String(f?.status || "") !== "removed" && (fn.endsWith(".gs") || fn.endsWith("master-sheet-contract.json"));
  });
  if (touchesGsOrContract && sheetsSimulatorPassed === undefined && headSha) {
    try {
      const simChecksData = await helpers.ghFetch(
        env,
        `/repos/${org}/${repoSlug}/commits/${headSha}/check-runs?per_page=100`
      );
      const simRuns = Array.isArray(simChecksData?.check_runs) ? simChecksData.check_runs : [];
      sheetsSimulatorPassed = simRuns.some(
        (r) =>
          r.status === "completed" &&
          String(r.conclusion || "").toLowerCase() === "success" &&
          /(?:ci-node|ci-summary-gate|sheets.*sim|arbitration-gate\s*\/\s*governance-arbitration-quorum)/i.test(String(r.name || ""))
      );
    } catch (simErr) {
      console.warn(`AE-SIM-04 live check-run lookup warning for ${repoSlug}@${headSha}:`, simErr?.message || simErr);
      sheetsSimulatorPassed = false;
    }
  }

  const isDependabot = isDependabotPullRequest({
    author: prAuthor,
    headRef: prHeadRef,
    authorId: prAuthorId,
    authorType: prAuthorType,
    changedFiles: files,
  });

  // 4. Evaluate 5 Control-Plane Arbiters + Dynamic Downstream Consumer Arbiters + CG-ALGO-01 + GOV-STAGE-11
  const algorithmRegistry =
    options.algorithmRegistry !== undefined
      ? options.algorithmRegistry
      : await fetchAlgorithmRegistryCached(env, helpers, org);
  let labelActors = options.labelActors || null;
  if (!labelActors && prLabelNames.some((l) => l === "hotfix:emergency-main" || l === "override:architect")) {
    labelActors = {};
    try {
      const evts = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/events?per_page=100`);
      for (const ev of Array.isArray(evts) ? evts : []) {
        if (ev?.event === "labeled" && ev?.label?.name && ev?.actor?.login) {
          labelActors[String(ev.label.name).toLowerCase()] = String(ev.actor.login);
        }
      }
    } catch {}
  }

  let existingReviews = Array.isArray(options.existingReviews) ? options.existingReviews : null;
  if (!existingReviews) {
    try {
      const fetchedRev = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls/${prNumber}/reviews?per_page=100`);
      existingReviews = Array.isArray(fetchedRev) ? fetchedRev : [];
    } catch {
      existingReviews = [];
    }
  }

  let stageQaLinkage = {};
  if (isPromoCandidate && (isBotAuthor || /^metarang-bot-1001/i.test(prAuthor))) {
    try {
      stageQaLinkage = await fetchLinkedStagingContext(env, helpers.ghFetch, { org, repo: repoSlug, taskUid: extractLinkageTaskUid(pr.body), stageBranch });
    } catch (linkErr) {
      console.warn(`Stage-QA linkage lookup failed for ${repoSlug}#${prNumber} (fail-closed):`, linkErr?.message || linkErr);
      stageQaLinkage = { stageQaLinkFailed: true };
    }
  }

  const evaluation = evaluateFiveVaultArbitration({
    ...stageQaLinkage,
    repo: repoSlug,
    prNumber,
    prTitle: pr.title || "",
    prBody: pr.body || "",
    prAuthor,
    prAuthorId,
    prAuthorType,
    prHeadRef,
    prBaseRef,
    headSha,
    dokployStageEnabled,
    stageBranch,
    stageHeadSha,
    stageCiVerified,
    sheetsSimulatorPassed,
    prComments,
    evaluatedAt,
    evaluationKind,
    prLabels: prLabelNames,
    labelActors: labelActors || {},
    prReviews: existingReviews,
    isBot: isBotAuthor || isDependabot,
    isDependabot,
    files,
    concurrentOverlaps,
    baseDocRevs: options.baseDocRevs || {},
    headDocRevs: options.headDocRevs || {},
    companionPrs: companionPrs || {},
    consumerGraph,
    impactedConsumers: options.impactedConsumers || null,
    algorithmRegistry,
  });

  let dataImpactManifest = null;
  if (evaluation.dataSovereignty?.dataFiles?.length > 0) {
    dataImpactManifest = await buildDataImpactManifest(files);
    evaluation.dataImpactManifest = dataImpactManifest;
    evaluation.summaryMarkdown = `${evaluation.summaryMarkdown}\n\n${renderDataImpactMarkdown(dataImpactManifest)}`;
  }

  // 4b. Auto-supersede stale duplicate / obsolete workflow PRs if detected
  const supersededClosed = [];
  if (
    options.autoCloseSuperseded !== false &&
    Array.isArray(evaluation.th04Lease?.supersededPrs) &&
    evaluation.th04Lease.supersededPrs.length > 0
  ) {
    for (const sup of evaluation.th04Lease.supersededPrs) {
      try {
        await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${sup.prNumber}/comments`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            body: [
              `### ♻️ بسته‌شدن خودکار PR منسوخ/تکراری (\`${sup.reason}\`) | Auto-Superseded Stale PR`,
              "",
              `- **فارسی:** این PR به دلیل جایگزینی توسط PR جدیدتر و فعال #${prNumber} روی فایل(های) \`${sup.files.join(", ")}\` منسوخ تشخیص داده شد و جهت رفع بن‌بست صف ادغام \`TH-04\` به صورت خودکار بسته می‌شود.`,
              `- **English:** Automatically superseded and closed by active PR #${prNumber} on \`${sup.files.join(", ")}\` (\`${sup.reason}\`) to prevent \`TH-04\` overlap deadlocks.`,
            ].join("\n"),
          }),
        });
        await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls/${sup.prNumber}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ state: "closed" }),
        });
        supersededClosed.push({ prNumber: sup.prNumber, reason: sup.reason, closed: true });
      } catch {
        supersededClosed.push({ prNumber: sup.prNumber, reason: sup.reason, closed: false });
      }
    }
  }

  // 4c. Idempotently auto-register companion downstream adaptation issues `[MR-SYNC-...]` on breaking contract VETO
  let syncIssuesRegistered = [];
  if (
    options.autoRegisterSyncIssues !== false &&
    Array.isArray(evaluation.requiredSyncIssues) &&
    evaluation.requiredSyncIssues.length > 0
  ) {
    syncIssuesRegistered = await ensureCompanionSyncIssues(env, helpers, evaluation.requiredSyncIssues, {
      existingHubIssues: options.existingHubIssues,
    });
  }

  // 5. Idempotent ARB-DIGEST Comment Deduplication (`Zero-PATCH` + `Zero-4x-Spam`)
  const arbDigest = await computeArbitrationDigest({
    headSha,
    baseRef: prBaseRef,
    verdict: evaluation.verdict,
    failedRules: evaluation.failedRuleCodes,
    blockingLeases: evaluation.blockingLeasePrs,
    taskUid: evaluation.taskUid,
    dataImpactDigest: dataImpactManifest?.data_impact_digest || "",
  });
  const digestMarker = formatArbitrationDigestMarker(arbDigest);
  const summaryWithDigest = `${digestMarker}\n${evaluation.summaryMarkdown}`;
  evaluation.arbDigest = arbDigest;
  evaluation.digestMarker = digestMarker;
  evaluation.summaryMarkdown = summaryWithDigest;

  const digestCacheKey = `${repoSlug}#${prNumber}:${arbDigest}`;
  let existingComments = Array.isArray(options.existingComments) ? options.existingComments : null;
  if (!existingComments) {
    try {
      const fetchedCmt = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/comments?per_page=100`);
      existingComments = Array.isArray(fetchedCmt) ? fetchedCmt : [];
    } catch {
      existingComments = [];
    }
  }
  const dedupCheck = shouldSuppressDuplicateArbitrationPost({
    existingReviews,
    existingComments,
    digest: arbDigest,
    headSha,
    verdict: evaluation.verdict,
    failedRules: evaluation.failedRuleCodes,
  });
  const duplicateRetrySkipped = Boolean(
    SEEN_ARBITRATION_DELIVERIES.has(digestCacheKey) || dedupCheck.suppress
  );
  if (duplicateRetrySkipped) {
    recordSeenArbitrationKey(digestCacheKey);
  }

  // 6. Publish deterministic GitHub Check Run (`governance-arbitration-quorum`) — ALWAYS refreshed even when duplicate comment is suppressed
  let checkRunId = null;
  const isData03Hold = Boolean(evaluation.dataSovereignty?.data03Blocked);
  if (headSha) {
    try {
      const cr = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/check-runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: ARBITRATION_CHECK_NAME,
          head_sha: headSha,
          status: "completed",
          conclusion: isData03Hold ? "action_required" : evaluation.verdict === "VETO" ? "failure" : "success",
          completed_at: evaluatedAt,
          output: {
            title: isData03Hold
              ? `🔒 ${DATA_HOLD_STATUS}`
              : evaluation.verdict === "VETO"
                ? `⛔ VETO (${evaluation.approvedCount}/${evaluation.totalArbiters} APPROVE, ${evaluation.vetoCount}/${evaluation.totalArbiters} VETO)`
                : `✅ APPROVED (${evaluation.approvedCount}/${evaluation.totalArbiters} Control-Plane & Consumer Arbiters)`,
            summary: summaryWithDigest,
          },
        }),
      });
      checkRunId = cr?.id || null;
    } catch {}
  }

  // 7. Sync arbitration status label (`arbitration:approved` vs `arbitration:veto` + `arbitration:architect-data-review`)
  const targetArbLabel = evaluation.verdict === "VETO" ? "arbitration:veto" : "arbitration:approved";
  const staleArbLabel = evaluation.verdict === "VETO" ? "arbitration:approved" : "arbitration:veto";
  await ensureRepoLabelExists(env, helpers, repoSlug, targetArbLabel);
  const labelsToAdd = [targetArbLabel];
  if (isData03Hold) {
    await ensureRepoLabelExists(env, helpers, repoSlug, DATA_ARBITRATION_LABEL);
    labelsToAdd.push(DATA_ARBITRATION_LABEL);
  }
  await helpers
    .ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/labels`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ labels: labelsToAdd }),
    })
    .catch(() => {});
  await helpers
    .ghFetch(
      env,
      `/repos/${org}/${repoSlug}/issues/${prNumber}/labels/${encodeURIComponent(staleArbLabel)}`,
      { method: "DELETE" }
    )
    .catch(() => {});
  if (!isData03Hold) {
    await helpers
      .ghFetch(
        env,
        `/repos/${org}/${repoSlug}/issues/${prNumber}/labels/${encodeURIComponent(DATA_ARBITRATION_LABEL)}`,
        { method: "DELETE" }
      )
      .catch(() => {});
  }

  // 7b. Prevent premature APPROVE review while CI/Security/Spec gates are pending or failing
  let ciGatesReady = options.ciGatesReady !== undefined ? Boolean(options.ciGatesReady) : null;
  if (ciGatesReady === null && evaluation.verdict === "APPROVE" && !isBotAuthor && headSha) {
    try {
      const checksResp = await helpers.ghFetch(
        env,
        `/repos/${org}/${repoSlug}/commits/${headSha}/check-runs?per_page=100`
      );
      if (Array.isArray(checksResp?.check_runs)) {
        const nonArbRuns = checksResp.check_runs.filter(
          (r) => String(r?.name || "") !== ARBITRATION_CHECK_NAME
        );
        ciGatesReady =
          nonArbRuns.length > 0 &&
          nonArbRuns.every(
            (r) =>
              r?.status === "completed" &&
              ["success", "skipped", "neutral"].includes(String(r?.conclusion || "").toLowerCase())
          );
      } else {
        ciGatesReady = false;
      }
    } catch {
      ciGatesReady = false;
    }
  }

  // 8. Append-Only Chronological PR Box Posting (NEVER PATCH earlier comments/reviews; suppress identical ARB-DIGEST)
  let reviewSubmitted = null;
  let timelinePost = null;
  if (duplicateRetrySkipped) {
    timelinePost = {
      channel: "skipped_same_sha_retry",
      arb_digest: arbDigest,
      dedup_key: evaluation.dedupKey,
      reason: dedupCheck.reason || "IDENTICAL_ARBITRATION_DIGEST_ALREADY_POSTED",
    };
  } else if (!isBotAuthor && headSha) {
    const reviewEvent =
      evaluation.verdict === "VETO"
        ? "REQUEST_CHANGES"
        : ciGatesReady
          ? "APPROVE"
          : "COMMENT";
    try {
      const rev = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls/${prNumber}/reviews`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          commit_id: headSha,
          event: reviewEvent,
          body: summaryWithDigest,
        }),
      });
      reviewSubmitted = { id: rev?.id || null, event: reviewEvent };
      timelinePost = {
        channel: "pr_review",
        id: rev?.id || null,
        event: reviewEvent,
        head_sha: headSha,
        arb_digest: arbDigest,
      };
      recordSeenArbitrationKey(digestCacheKey);
    } catch (err) {
      reviewSubmitted = { error: err?.message || String(err), event: reviewEvent };
      try {
        const cm = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/comments`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            body: summaryWithDigest,
          }),
        });
        timelinePost = {
          channel: "pr_comment_fallback",
          id: cm?.id || null,
          head_sha: headSha,
          arb_digest: arbDigest,
          fallback_from: reviewEvent,
        };
        recordSeenArbitrationKey(digestCacheKey);
      } catch (commentErr) {
        timelinePost = {
          channel: "failed",
          error: commentErr?.message || String(commentErr),
        };
      }
    }
  } else {
    try {
      const cm = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/comments`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          body: summaryWithDigest,
        }),
      });
      timelinePost = {
        channel: "pr_comment",
        id: cm?.id || null,
        head_sha: headSha,
        arb_digest: arbDigest,
      };
      recordSeenArbitrationKey(digestCacheKey);
    } catch (commentErr) {
      timelinePost = {
        channel: "failed",
        error: commentErr?.message || String(commentErr),
      };
    }
  }

  // 9. Dispatch dedicated Bale alert card when ANY arbiter casts VETO + P0 PRIV-04 Cyber-Security alert (channel 5598386950)
  let baleVetoNotified = false;
  let priv04SecurityAlertSent = false;
  if (evaluation.privilegeEscalationViolations.length > 0) {
    const privAlertKey = `priv04:${repoSlug}#${prNumber}:${arbDigest}`;
    if (!SEEN_ARBITRATION_DELIVERIES.has(privAlertKey)) {
      const alertCard = buildPriv04SecurityAlertCard({
        repoSlug,
        prNumber,
        prAuthor,
        prUrl: pr.html_url || `https://github.com/${org}/${repoSlug}/pull/${prNumber}`,
        headSha,
        violations: evaluation.privilegeEscalationViolations,
      });
      if (env.BALE_ROUTER && typeof env.BALE_ROUTER.notifyRepo === "function") {
        try {
          await env.BALE_ROUTER.notifyRepo("security-http3-api", alertCard, {
            event: "gov_priv_13_p0_alert",
            chat_id: CENTRAL_SECURITY_CHANNEL_ID,
            channel: "CENTRAL_SECURITY_AND_GATE",
            repo_slug: repoSlug,
            pr_number: prNumber,
            pr_author: prAuthor,
            head_sha: headSha,
            rule_codes: [...new Set(evaluation.privilegeEscalationViolations.map((v) => v.ruleCode))],
          });
          priv04SecurityAlertSent = true;
          recordSeenArbitrationKey(privAlertKey);
        } catch {}
      } else if (typeof helpers.notifyBale === "function") {
        await helpers
          .notifyBale(env, alertCard, "security-http3-api", {
            event: "gov_priv_13_p0_alert",
            chat_id: CENTRAL_SECURITY_CHANNEL_ID,
            channel: "CENTRAL_SECURITY_AND_GATE",
            pr_number: prNumber,
          })
          .catch(() => {});
        priv04SecurityAlertSent = true;
        recordSeenArbitrationKey(privAlertKey);
      }
    }
  }

  let data14AlertSent = false;
  if (evaluation.dataSovereignty?.blocked && !priv04SecurityAlertSent) {
    const dataAlertKey = `data14:${repoSlug}#${prNumber}:${arbDigest}`;
    if (!SEEN_ARBITRATION_DELIVERIES.has(dataAlertKey)) {
      const dataCard = buildDataSovereigntyAlertCard({
        repoSlug,
        prNumber,
        prAuthor,
        prUrl: pr.html_url || `https://github.com/${org}/${repoSlug}/pull/${prNumber}`,
        headSha,
        scan: evaluation.dataSovereignty,
        manifest: dataImpactManifest,
      });
      if (env.BALE_ROUTER && typeof env.BALE_ROUTER.notifyRepo === "function") {
        try {
          await env.BALE_ROUTER.notifyRepo("security-http3-api", dataCard, {
            event: "gov_data_14_alert",
            chat_id: CENTRAL_SECURITY_CHANNEL_ID,
            channel: "CENTRAL_SECURITY_AND_GATE",
            repo_slug: repoSlug,
            pr_number: prNumber,
            head_sha: headSha,
            rule_codes: evaluation.dataSovereignty.vetoCodes,
          });
          data14AlertSent = true;
          recordSeenArbitrationKey(dataAlertKey);
        } catch {}
      } else if (typeof helpers.notifyBale === "function") {
        await helpers
          .notifyBale(env, dataCard, "security-http3-api", {
            event: "gov_data_14_alert",
            chat_id: CENTRAL_SECURITY_CHANNEL_ID,
            channel: "CENTRAL_SECURITY_AND_GATE",
            pr_number: prNumber,
          })
          .catch(() => {});
        data14AlertSent = true;
        recordSeenArbitrationKey(dataAlertKey);
      }
    }
  }

  if (evaluation.verdict === "VETO" && !duplicateRetrySkipped) {
    if (env.BALE_ROUTER && typeof env.BALE_ROUTER.notifyArbitrationVerdict === "function") {
      try {
        await env.BALE_ROUTER.notifyArbitrationVerdict({
          repo_slug: repoSlug,
          pr_number: prNumber,
          pr_title: pr.title || "",
          pr_author: prAuthor || "contributor",
          pr_url: pr.html_url || `https://github.com/${org}/${repoSlug}/pull/${prNumber}`,
          verdict: "VETO",
          approved_count: evaluation.approvedCount,
          veto_count: evaluation.vetoCount,
          veto_arbiters: evaluation.vetoArbiters,
          reasons: evaluation.allVetoReasons,
        });
        baleVetoNotified = true;
      } catch {}
    } else if (typeof helpers.notifyBale === "function") {
      await helpers
        .notifyBale(
          env,
          `⛔ وتو شورای داوری حاکمیتی (VETO) روی ${repoSlug}#${prNumber}\nداور(ها): ${evaluation.vetoArbiters.join("، ")}\n${evaluation.allVetoReasons.slice(0, 3).join("\n")}\n🔗 ${pr.html_url || ""}`,
          repoSlug,
          { event: "governance_arbitration_veto", pr_number: prNumber }
        )
        .catch(() => {});
      baleVetoNotified = true;
    }
  }

  return {
    ok: true,
    repo: repoSlug,
    pr_number: prNumber,
    metadata_applied: {
      labels_added: metaPlan.labelsToAdd,
      assignees_added: metaPlan.assigneesToAdd,
    },
    check_run_id: checkRunId,
    review_submitted: reviewSubmitted,
    timeline_post: timelinePost,
    duplicate_retry_skipped: duplicateRetrySkipped,
    arb_digest: arbDigest,
    ci_gates_ready: ciGatesReady,
    superseded_closed: supersededClosed,
    sync_issues_registered: syncIssuesRegistered,
    bale_veto_notified: baleVetoNotified,
    priv04_security_alert_sent: priv04SecurityAlertSent,
    ...evaluation,
  };
}

/**
 * Post-Merge / Post-Close Automatic Unblock & Branch Update (`pull_request.closed`):
 * Finds open PRs in the same repo holding `TH-04-QUEUED` / `arbitration:veto` against
 * the closed/merged PR #N, triggers `update-branch` (or `@dependabot rebase`), and
 * re-runs `runPullRequestArbitration` ONLY when branch update did not emit a fresh
 * `pull_request.synchronize` webhook (eliminating TH-04 double-arbitration).
 */
export async function handlePullRequestClosedUnblockQueue(env, payload, helpers, options = {}) {
  const closedPr = payload?.pull_request;
  const repoSlug = String(payload?.repository?.name || "").trim();
  if (!closedPr || !repoSlug) {
    return { ok: false, reason: "MISSING_PR_OR_REPO", unblocked: [] };
  }

  const org = env.GITHUB_ORG || "WORLD-OF-METARANG";
  const closedNum = Number(closedPr.number);
  const wasMerged = Boolean(closedPr.merged);
  const unblocked = [];

  let openPrs = Array.isArray(options.openPrs) ? options.openPrs : [];
  if (!Array.isArray(options.openPrs)) {
    try {
      const fetched = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls?state=open&per_page=25`);
      if (Array.isArray(fetched)) openPrs = fetched;
    } catch {
      openPrs = [];
    }
  }

  for (const candidate of openPrs) {
    if (!candidate?.number || Number(candidate.number) === closedNum) continue;
    const labels = (candidate.labels || []).map((l) => String(typeof l === "string" ? l : l?.name || "").toLowerCase());
    let queuedAgainstClosed = labels.includes("arbitration:veto");

    if (!queuedAgainstClosed) {
      try {
        const comments = await helpers.ghFetch(
          env,
          `/repos/${org}/${repoSlug}/issues/${candidate.number}/comments?per_page=50`
        );
        if (Array.isArray(comments)) {
          queuedAgainstClosed = comments.some((c) => {
            const b = String(c?.body || "");
            return (
              (b.includes("TH-04-QUEUED") || b.includes("TH-04")) &&
              b.includes(`#${closedNum}`)
            );
          });
        }
      } catch {}
    }

    if (!queuedAgainstClosed) continue;

    const candAuthor = String(candidate.user?.login || "");
    const candIsDep = isDependabotPullRequest({
      author: candAuthor,
      headRef: candidate.head?.ref || "",
      authorId: candidate.user?.id ?? null,
      authorType: String(candidate.user?.type || ""),
    });
    let branchAction = "none";

    if (wasMerged) {
      if (candIsDep) {
        try {
          await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${candidate.number}/comments`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              body: `@dependabot rebase\n\n<!-- METARANG-TH04-UNBLOCK {"closed_pr":${closedNum},"target_pr":${candidate.number}} -->\n> 🔄 Active Lease-Holder PR #${closedNum} merged — triggering automatic Dependabot rebase & TH-04 re-arbitration.`,
            }),
          });
          branchAction = "dependabot_rebase";
        } catch {
          branchAction = "dependabot_rebase_failed";
        }
      } else {
        try {
          await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls/${candidate.number}/update-branch`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(
              candidate.head?.sha ? { expected_head_sha: candidate.head.sha } : {}
            ),
          });
          branchAction = "update_branch";
        } catch {
          branchAction = "update_branch_skipped";
        }
      }
    }

    // Avoid TH-04 double-arbitration: when update-branch or @dependabot rebase succeeded,
    // GitHub immediately fires pull_request.synchronize on the updated head SHA.
    if (branchAction === "update_branch" || branchAction === "dependabot_rebase") {
      unblocked.push({
        pr_number: candidate.number,
        branch_action: branchAction,
        new_verdict: "DEFERRED_TO_SYNCHRONIZE",
        th04_status: "REBASE_TRIGGERED",
        deferred_to_synchronize: true,
      });
      continue;
    }

    const arbResult = await runPullRequestArbitration(
      env,
      { repository: { name: repoSlug }, pull_request: candidate },
      helpers,
      {
        ...options,
        evaluationKind: `arbitration-quorum-unblock-${closedNum}`,
        files: options.filesByPr?.[candidate.number],
        concurrentOverlaps: options.overlapsByPr?.[candidate.number],
      }
    );

    unblocked.push({
      pr_number: candidate.number,
      branch_action: branchAction,
      new_verdict: arbResult.verdict,
      th04_status: arbResult.th04Lease?.status || "UNKNOWN",
    });
  }

  return {
    ok: true,
    repo: repoSlug,
    closed_pr: closedNum,
    merged: wasMerged,
    unblocked_count: unblocked.length,
    unblocked,
  };
}
