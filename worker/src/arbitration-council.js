/**
 * WORLD-OF-METARANG Control-Plane 5-Vault Governance Bot Arbitration Council & Veto Engine
 * Task-UID: MR-ARBITRATION-GATE-AND-MEDIA-FIX-01 / MR-ARB-CHRONOLOGICAL-BILINGUAL-01
 *
 * Executes on pull_request (opened, synchronize, reopened):
 *   1. Auto-populates canonical PR taxonomy labels & assigns PR author if unassigned.
 *   2. Evaluates 5 specialized control-plane arbiters:
 *        - arbiter:task-hub                 (Task-UID scope, Refs/Closes #N linkage, concurrent-PR file overlap)
 *        - arbiter:ci-actions               (workflow/action SHA pinning, secret hygiene, Zero-Override non-bypass)
 *        - arbiter:repo-topology-code-graph (cross-repo contract parity, structural deletions, blast-radius safety)
 *        - arbiter:audit-engine             (10-layer stability regression & test/guard deletion check)
 *        - arbiter:executive-specs-docs     (architectural charter compliance & monotonic METARANG-DOC-REV)
 *   3. Publishes deterministic GitHub Check Run `governance-arbitration-quorum`.
 *   4. Preserves the multi-bot, append-only chronological PR timeline (NO bot consolidation, NO in-place PATCH):
 *        - Strictly deduplicates webhook redeliveries ONLY on `(repo, pr_number, head_sha, evaluation_kind)`.
 *        - Every new commit SHA appends a fresh timestamped Bilingual (Persian + English) report box at the bottom
 *          of the PR timeline without ever editing earlier boxes (`0` PATCH calls).
 *        - Human PRs receive a formal PR Review (`REQUEST_CHANGES` on VETO, `APPROVE` on 5/5) with automatic
 *          fallback to a chronological PR Comment if GitHub rejects self-authored reviews.
 *        - Bot-authored PRs (e.g., Dependabot, governance bots) receive a chronological PR Comment box so every
 *          verdict (especially VETO) is clearly explained inside the PR conversation.
 */

import { mapRepoToDomain, getLabelStyle } from "./taxonomy-labels.js";

export const ARBITRATION_CHECK_NAME = "governance-arbitration-quorum";
export const DEFAULT_EVALUATION_KIND = "arbitration-quorum";

export const ARBITER_DEFINITIONS = Object.freeze([
  {
    id: "arbiter:task-hub",
    domain: "Task-UID Scope, Linkage & Concurrent Overlap",
    domainFa: "هم‌ترازی Task-UID، ارجاع ایشو و ایزوله‌سازی PR هم‌زمان",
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
const TEST_FILE_RE = /(?:^|\/)(?:__tests__|tests?)\/|(?:^|\/)(?:test_|spec_)|(?:^|\/)(?:tests?|specs?)\.[a-z0-9]+$|(?:[._-](?:tests?|specs?)\.)|(?:(?:Test|Tests|Spec|Specs)\.[a-z0-9]+$)|(?:\.t\.sol$)/i;
const RUNTIME_CODE_RE = /\.(?:js|mjs|cjs|ts|tsx|py|go|php|sol|cs)$/i;
const BUGFIX_BRANCH_RE = /^(?:fix|bugfix|hotfix)\//i;
const BUGFIX_TITLE_RE = /^fix(?:\([^)]*\))?!?:/i;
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
  "arbitration:approved": { color: "16A34A", description: "5/5 Control-Plane Arbitration Quorum Approved" },
  "arbitration:veto": { color: "DC2626", description: "Blocked by Control-Plane Governance Arbiter VETO" },
});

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
  if (direct) return direct;
  const uidLine = String(prBody || "").match(/\*?\*?Task-UIDs?:?\*?\*?:?\s*([^\n\r]+)/i);
  const fromBodyLine = uidLine ? uidLine[1].match(TASK_UID_RE) || [] : [];
  if (fromBodyLine.length > 0) return fromBodyLine[0].toUpperCase();
  const fromTitle = String(prTitle || "").match(TASK_UID_RE) || [];
  if (fromTitle.length > 0) return fromTitle[0].toUpperCase();
  const fromBodyAny = String(prBody || "").match(TASK_UID_RE) || [];
  if (fromBodyAny.length > 0) return fromBodyAny[0].toUpperCase();
  return "";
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
  const prHeadRef = String(context.prHeadRef || context.headRef || "").trim();
  const headSha = String(context.headSha || context.head_sha || "").trim();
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
  const isBot = Boolean(context.isBot);
  const files = Array.isArray(context.files) ? context.files : [];
  const concurrentOverlaps = Array.isArray(context.concurrentOverlaps) ? context.concurrentOverlaps : [];
  const baseDocRevs = context.baseDocRevs && typeof context.baseDocRevs === "object" ? context.baseDocRevs : {};
  const headDocRevs = context.headDocRevs && typeof context.headDocRevs === "object" ? context.headDocRevs : {};
  const resolvedTaskUid = extractTaskUid(prTitle, prBody, context.taskUid || context.task_uid);

  const votes = [];

  // 1. arbiter:task-hub — Task-UID scope alignment, sub-issue linkage, concurrent-PR overlap
  const thFindings = [];
  if (!isBot) {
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
  }
  for (const ov of concurrentOverlaps) {
    const shared = Array.isArray(ov?.files) ? ov.files : [];
    if (shared.length > 0) {
      const sampleFiles = shared.slice(0, 5).map((fn) => `\`${fn}\``).join(", ");
      const rawFiles = shared.slice(0, 5).join(", ");
      thFindings.push({
        ruleCode: "TH-04",
        evidence: `Overlap with PR #${ov.prNumber}: ${sampleFiles}`,
        reasonEn: `Concurrent open PR #${ov.prNumber} modifies overlapping file(s): ${rawFiles}.`,
        reasonFa: `تداخل هم‌زمان فایل‌ها با PR باز #${ov.prNumber} روی فایل(های): ${sampleFiles}.`,
        remediationEn: `Serialize merges to avoid silent conflict drift: merge or close PR #${ov.prNumber} first, then rebase this branch (\`git fetch origin && git rebase origin/main && git push --force-with-lease\`) — or comment \`@dependabot rebase\` for Dependabot PRs.`,
        remediationFa: `ابتدا PR #${ov.prNumber} را ادغام یا تعیین‌تکلیف کنید و سپس این شاخه را روی \`main\` جدید بازپایه (\`git rebase origin/main\`) کنید (برای PRهای Dependabot پس از ادغام PR متداخل، عبارت \`@dependabot rebase\` را کامنت کنید).`,
      });
    }
  }
  votes.push({
    arbiter: "arbiter:task-hub",
    domain: ARBITER_DEFINITIONS[0].domain,
    domainFa: ARBITER_DEFINITIONS[0].domainFa,
    vote: thFindings.length ? "VETO" : "APPROVE",
    ruleCodes: thFindings.length ? [...new Set(thFindings.map((f) => f.ruleCode))] : ["TH-PASS"],
    evidence: thFindings.length
      ? thFindings.map((f) => `\`${f.ruleCode}\`: ${f.evidence}`).join("; ")
      : `\`TH-PASS\`: ${resolvedTaskUid ? `Task-UID \`${resolvedTaskUid}\`` : "Bot/Isolated PR"} · 0 overlaps`,
    reasons: thFindings.length
      ? thFindings.map((f) => f.reasonEn)
      : ["Task-UID scope, Hub issue linkage, and concurrent-PR isolation verified."],
    reasonsFa: thFindings.length
      ? thFindings.map((f) => f.reasonFa)
      : ["هم‌ترازی Task-UID، ارجاع ایشوی مرکزی و نبود تداخل هم‌زمان با سایر PRهای باز تأیید شد."],
    findings: thFindings,
  });

  // 2. arbiter:ci-actions — Workflow/action integrity, SHA pinning, secret hygiene & non-bypass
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
  votes.push({
    arbiter: "arbiter:ci-actions",
    domain: ARBITER_DEFINITIONS[1].domain,
    domainFa: ARBITER_DEFINITIONS[1].domainFa,
    vote: ciFindings.length ? "VETO" : "APPROVE",
    ruleCodes: ciFindings.length ? [...new Set(ciFindings.map((f) => f.ruleCode))] : ["CI-PASS"],
    evidence: ciFindings.length
      ? ciFindings.map((f) => `\`${f.ruleCode}\`: ${f.evidence}`).join("; ")
      : "`CI-PASS`: 0 workflow/SHA/Zero-Override violations",
    reasons: ciFindings.length
      ? ciFindings.map((f) => f.reasonEn)
      : ["Workflow integrity, 40-char SHA pinning, and Zero-Override non-bypass verified."],
    reasonsFa: ciFindings.length
      ? ciFindings.map((f) => f.reasonFa)
      : ["سلامت ورک‌فلوها، پین ۴۰ کاراکتری اکشن‌ها و عدم دور زدن اسکنرهای Zero-Override تأیید شد."],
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
  votes.push({
    arbiter: "arbiter:repo-topology-code-graph",
    domain: ARBITER_DEFINITIONS[2].domain,
    domainFa: ARBITER_DEFINITIONS[2].domainFa,
    vote: topoFindings.length ? "VETO" : "APPROVE",
    ruleCodes: topoFindings.length ? [...new Set(topoFindings.map((f) => f.ruleCode))] : ["TOPO-PASS"],
    evidence: topoFindings.length
      ? topoFindings.map((f) => `\`${f.ruleCode}\`: ${f.evidence}`).join("; ")
      : `\`TOPO-PASS\`: ${files.length} file(s) · 0 contract/schema breaks`,
    reasons: topoFindings.length
      ? topoFindings.map((f) => f.reasonEn)
      : ["Cross-repo contract parity and blast-radius invariants preserved."],
    reasonsFa: topoFindings.length
      ? topoFindings.map((f) => f.reasonFa)
      : ["تطابق قراردادهای میان‌مخزنی و ایمنی شعاع انفجار بدون حذف ساختاری حفظ شده است."],
    findings: topoFindings,
  });

  // 4. arbiter:audit-engine — 10-layer stability regression, bugfix test guard & test/guard deletion check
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
    if (fname.endsWith(".pyc") || fname.includes("__pycache__/")) {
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
  const touchedTestFiles = files
    .filter((f) => String(f.status || "") !== "removed" && TEST_FILE_RE.test(String(f.filename || "")))
    .map((f) => String(f.filename));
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
      : ["Zero stability regression, test/guard deletion, or binary artifact risk detected."],
    reasonsFa: auditFindings.length
      ? auditFindings.map((f) => f.reasonFa)
      : ["هیچ افت پایداری، حذف تست/گارد امنیتی یا بایت‌کد ممنوع شناسایی نشد."],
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

  const vetoArbiters = votes.filter((v) => v.vote === "VETO").map((v) => v.arbiter);
  const approvedCount = votes.filter((v) => v.vote === "APPROVE").length;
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
      : "### ✅ تأیید اجماع شورای داوری حاکمیتی (۵/۵) | Governance Arbitration Quorum Approved";

  const taskUidDisplay = resolvedTaskUid ? `\`${resolvedTaskUid}\`` : "`N/A (Automated / Unlinked)`";

  const voteRows = votes
    .map((v) => {
      const verdictCell = v.vote === "VETO" ? "⛔ `VETO` (وتو)" : "✅ `APPROVE` (تأیید)";
      const bilingualDesc = `**FA:** ${v.reasonsFa.join(" ")}<br>**EN:** ${v.reasons.join(" ")}`;
      return `| \`${v.arbiter}\` | ${verdictCell} | ${escapeTableCell(v.evidence)} | ${escapeTableCell(bilingualDesc)} |`;
    })
    .join("\n");

  const sections = [
    legacyMarker,
    boxMarker,
    headerLine,
    "",
    `- **Commit SHA / کامیت ارزیابی‌شده:** \`${shortSha}\`${headSha ? ` (\`${headSha}\`)` : ""}`,
    `- **Evaluated At / زمان ارزیابی (UTC):** \`${evaluatedAt}\``,
    `- **Task-UID / شناسه تسک:** ${taskUidDisplay}`,
    `- **Check Run:** \`${ARBITRATION_CHECK_NAME}\` · **Quorum Tally / نتیجه اجماع:** \`${approvedCount}/5 APPROVE\` · \`${vetoArbiters.length}/5 VETO\``,
    verdict === "VETO"
      ? `- **Merge Enforcement / وضعیت ادغام:** ⛔ **مسدودشده (BLOCKED)** — وتو توسط ${vetoArbiters.map((a) => `\`${a}\``).join("، ")}`
      : `- **Merge Enforcement / وضعیت ادغام:** ✅ **آزاد برای ادغام (CLEARED)** — تأیید کامل هر ۵ داور کنترل‌پلین بدون وتو`,
    "",
    "| داور / Arbiter | رأی / Verdict | کد قانون و شواهد فایل / Rule & File Evidence | شرح دوزبانه (فارسی + English) |",
    "| :--- | :---: | :--- | :--- |",
    voteRows,
  ];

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

  return {
    checkName: ARBITRATION_CHECK_NAME,
    verdict,
    approvedCount,
    vetoCount: vetoArbiters.length,
    vetoArbiters,
    allVetoReasons,
    allVetoFindings,
    votes,
    headSha,
    shortSha,
    evaluatedAt,
    taskUid: resolvedTaskUid,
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

async function detectSameShaAlreadyPosted(env, helpers, { org, repoSlug, prNumber, headSha, evaluationKind, dedupKey }) {
  if (!headSha) return false;
  if (SEEN_ARBITRATION_DELIVERIES.has(dedupKey)) {
    return true;
  }

  const target = { repo: repoSlug, prNumber, headSha, evaluationKind };
  try {
    const existingReviews = await helpers.ghFetch(
      env,
      `/repos/${org}/${repoSlug}/pulls/${prNumber}/reviews?per_page=100`
    );
    if (Array.isArray(existingReviews) && hasMatchingSameShaArbitrationBox(existingReviews, target)) {
      recordSeenArbitrationKey(dedupKey);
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
      recordSeenArbitrationKey(dedupKey);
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
  const isBotAuthor =
    pr.user?.type === "Bot" ||
    String(pr.user?.login || "").endsWith("[bot]") ||
    (pr.labels || []).some((l) => (typeof l === "string" ? l : l?.name) === "automation:auto-merge");

  // 1. Load repo registry (optional, falls back gracefully)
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
      .ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/assignees`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ assignees: metaPlan.assigneesToAdd }),
      })
      .catch(() => {});
  }

  // 3. Gather PR changed files and detect concurrent open-PR file overlaps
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
        const openPrs = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls?state=open&per_page=15`);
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
                concurrentOverlaps.push({ prNumber: other.number, files: shared });
              }
            } catch {}
          }
        }
      } catch {}
    }
  }

  // 4. Evaluate the 5 Specialized Control-Plane Arbiters
  const evaluation = evaluateFiveVaultArbitration({
    repo: repoSlug,
    prNumber,
    prTitle: pr.title || "",
    prBody: pr.body || "",
    prHeadRef: pr.head?.ref || "",
    headSha,
    evaluatedAt,
    evaluationKind,
    prLabels: (pr.labels || []).map((l) => (typeof l === "string" ? l : l?.name)).filter(Boolean),
    isBot: isBotAuthor,
    files,
    concurrentOverlaps,
    baseDocRevs: options.baseDocRevs || {},
    headDocRevs: options.headDocRevs || {},
  });

  // 5. Same-SHA Retry Guard ONLY — deduplicate strictly on (repo, pr_number, head_sha, evaluation_kind).
  //    Every new commit SHA appends a fresh chronological box; earlier comments are NEVER PATCHed.
  const duplicateRetrySkipped = await detectSameShaAlreadyPosted(env, helpers, {
    org,
    repoSlug,
    prNumber,
    headSha,
    evaluationKind,
    dedupKey: evaluation.dedupKey,
  });

  // 6. Publish deterministic GitHub Check Run (`governance-arbitration-quorum`)
  let checkRunId = null;
  if (headSha && !duplicateRetrySkipped) {
    try {
      const cr = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/check-runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: ARBITRATION_CHECK_NAME,
          head_sha: headSha,
          status: "completed",
          conclusion: evaluation.verdict === "VETO" ? "failure" : "success",
          completed_at: evaluatedAt,
          output: {
            title:
              evaluation.verdict === "VETO"
                ? `⛔ VETO (${evaluation.approvedCount}/5 APPROVE, ${evaluation.vetoCount}/5 VETO)`
                : `✅ APPROVED (5/5 Control-Plane Arbiters)`,
            summary: evaluation.summaryMarkdown,
          },
        }),
      });
      checkRunId = cr?.id || null;
    } catch {}
  }

  // 7. Sync arbitration status label (`arbitration:approved` vs `arbitration:veto`)
  const targetArbLabel = evaluation.verdict === "VETO" ? "arbitration:veto" : "arbitration:approved";
  const staleArbLabel = evaluation.verdict === "VETO" ? "arbitration:approved" : "arbitration:veto";
  await ensureRepoLabelExists(env, helpers, repoSlug, targetArbLabel);
  await helpers
    .ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/labels`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ labels: [targetArbLabel] }),
    })
    .catch(() => {});
  await helpers
    .ghFetch(
      env,
      `/repos/${org}/${repoSlug}/issues/${prNumber}/labels/${encodeURIComponent(staleArbLabel)}`,
      { method: "DELETE" }
    )
    .catch(() => {});

  // 8. Append-Only Chronological PR Box Posting (NEVER PATCH earlier comments/reviews):
  //    - Human PRs: formal PR Review (`REQUEST_CHANGES` on VETO, `APPROVE` on 5/5); on self-review 422/error,
  //      automatically fall back to a brand-new PR issue comment so the bilingual explanation is always visible.
  //    - Bot PRs (e.g., dependabot[bot], governance bots): post a brand-new chronological PR issue comment.
  let reviewSubmitted = null;
  let timelinePost = null;
  if (duplicateRetrySkipped) {
    timelinePost = {
      channel: "skipped_same_sha_retry",
      dedup_key: evaluation.dedupKey,
      reason: "EXACT_SAME_SHA_ALREADY_EVALUATED",
    };
  } else if (!isBotAuthor && headSha) {
    const reviewEvent = evaluation.verdict === "VETO" ? "REQUEST_CHANGES" : "APPROVE";
    try {
      const rev = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls/${prNumber}/reviews`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          commit_id: headSha,
          event: reviewEvent,
          body: evaluation.summaryMarkdown,
        }),
      });
      reviewSubmitted = { id: rev?.id || null, event: reviewEvent };
      timelinePost = {
        channel: "pr_review",
        id: rev?.id || null,
        event: reviewEvent,
        head_sha: headSha,
      };
      recordSeenArbitrationKey(evaluation.dedupKey);
    } catch (err) {
      reviewSubmitted = { error: err?.message || String(err), event: reviewEvent };
      try {
        const cm = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/comments`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            body: evaluation.summaryMarkdown,
          }),
        });
        timelinePost = {
          channel: "pr_comment_fallback",
          id: cm?.id || null,
          head_sha: headSha,
          fallback_from: reviewEvent,
        };
        recordSeenArbitrationKey(evaluation.dedupKey);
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
          body: evaluation.summaryMarkdown,
        }),
      });
      timelinePost = {
        channel: "pr_comment",
        id: cm?.id || null,
        head_sha: headSha,
      };
      recordSeenArbitrationKey(evaluation.dedupKey);
    } catch (commentErr) {
      timelinePost = {
        channel: "failed",
        error: commentErr?.message || String(commentErr),
      };
    }
  }

  // 9. Dispatch dedicated Bale alert card when ANY arbiter casts VETO (skip duplicate same-SHA retries)
  let baleVetoNotified = false;
  if (evaluation.verdict === "VETO" && !duplicateRetrySkipped) {
    if (env.BALE_ROUTER && typeof env.BALE_ROUTER.notifyArbitrationVerdict === "function") {
      try {
        await env.BALE_ROUTER.notifyArbitrationVerdict({
          repo_slug: repoSlug,
          pr_number: prNumber,
          pr_title: pr.title || "",
          pr_author: pr.user?.login || "contributor",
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
    bale_veto_notified: baleVetoNotified,
    ...evaluation,
  };
}
