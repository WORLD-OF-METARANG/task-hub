/**
 * WORLD-OF-METARANG Control-Plane 5-Vault Governance Bot Arbitration Council & Veto Engine
 * Task-UID: MR-ARBITRATION-GATE-AND-MEDIA-FIX-01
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
 *   4. On human-authored PRs, `world-of-metarang-governance-app[bot]` submits a formal PR Review:
 *        - `REQUEST_CHANGES` on ANY arbiter VETO (blocking merge + dispatching Bale VETO alert card)
 *        - `APPROVE` when all 5 arbiters approve with 0 vetoes.
 */

import { mapRepoToDomain, getLabelStyle } from "./taxonomy-labels.js";

export const ARBITRATION_CHECK_NAME = "governance-arbitration-quorum";

export const ARBITER_DEFINITIONS = Object.freeze([
  { id: "arbiter:task-hub", domain: "Task-UID Scope, Linkage & Concurrent Overlap" },
  { id: "arbiter:ci-actions", domain: "Workflow Integrity, SHA Pinning & Zero-Override" },
  { id: "arbiter:repo-topology-code-graph", domain: "Cross-Repo Contract Parity & Blast Radius" },
  { id: "arbiter:audit-engine", domain: "10-Layer Stability Regression & Test Guard" },
  { id: "arbiter:executive-specs-docs", domain: "Constitutional Charter & Monotonic Doc-Rev" },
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
  const prTitle = String(context.prTitle || "");
  const prBody = String(context.prBody || "");
  const prHeadRef = String(context.prHeadRef || context.headRef || "").trim();
  const rawLabels = Array.isArray(context.prLabels)
    ? context.prLabels
    : (Array.isArray(context.labels) ? context.labels : []);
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

  const votes = [];

  // 1. arbiter:task-hub — Task-UID scope alignment, sub-issue linkage, concurrent-PR overlap
  const thReasons = [];
  if (!isBot) {
    const uidLine = prBody.match(/\*?\*?Task-UIDs?:?\*?\*?:?\s*([^\n\r]+)/i);
    const uids = uidLine ? (uidLine[1].match(TASK_UID_RE) || []) : [];
    if (uids.length === 0) {
      thReasons.push("Missing valid `Task-UID` (`EP-*` or `MR-*`) in PR metadata.");
    }
    const missingHash = prBody.match(MISSING_HASH_RE);
    if (missingHash) {
      thReasons.push(`Malformed Hub ref missing '#': use \`Refs WORLD-OF-METARANG/task-hub#${missingHash[1]}\`.`);
    }
    if (!VALID_LINK_RE.test(prBody)) {
      thReasons.push("Missing linked Hub/sub-issue reference (`Refs` or `Closes WORLD-OF-METARANG/task-hub#<N>`).");
    }
  }
  for (const ov of concurrentOverlaps) {
    const shared = Array.isArray(ov?.files) ? ov.files : [];
    if (shared.length > 0) {
      thReasons.push(`Concurrent open PR #${ov.prNumber} modifies overlapping file(s): ${shared.slice(0, 5).join(", ")}.`);
    }
  }
  votes.push({
    arbiter: "arbiter:task-hub",
    domain: ARBITER_DEFINITIONS[0].domain,
    vote: thReasons.length ? "VETO" : "APPROVE",
    reasons: thReasons.length ? thReasons : ["Task-UID scope, Hub issue linkage, and concurrent-PR isolation verified."],
  });

  // 2. arbiter:ci-actions — Workflow/action integrity, SHA pinning, secret hygiene & non-bypass
  const ciReasons = [];
  for (const f of files) {
    const fname = String(f.filename || "");
    const status = String(f.status || "");
    const patch = String(f.patch || "");
    if (status === "removed" && SECURITY_GUARD_PATH_RE.test(fname)) {
      ciReasons.push(`Deleted mandatory Zero-Override governance/security file \`${fname}\`.`);
    }
    const added = extractAddedLines(patch);
    if (fname.startsWith(".github/workflows/") || fname.startsWith("actions/")) {
      for (const ln of added) {
        if (/secrets\s*:\s*inherit\b/i.test(ln)) {
          ciReasons.push(`\`${fname}\` introduces forbidden \`secrets: inherit\`.`);
        }
        if (
          /^\s*-?\s*uses:\s*[^@\s]+@(?:main|master|v\d+(?:\.\d+)*)\b/.test(ln) &&
          !ln.includes("WORLD-OF-METARANG/ci-actions/") &&
          !ln.includes("./")
        ) {
          ciReasons.push(`\`${fname}\` introduces unpinned 3rd-party action (40-char SHA required): \`${ln.trim()}\`.`);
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
            ciReasons.push(`\`${fname}\` introduces forbidden Zero-Override bypass (\`${bp.label}\`).`);
            break;
          }
        }
      }
    }
  }
  votes.push({
    arbiter: "arbiter:ci-actions",
    domain: ARBITER_DEFINITIONS[1].domain,
    vote: ciReasons.length ? "VETO" : "APPROVE",
    reasons: ciReasons.length ? ciReasons : ["Workflow integrity, 40-char SHA pinning, and Zero-Override non-bypass verified."],
  });

  // 3. arbiter:repo-topology-code-graph — Cross-repo contract parity, structural deletions & blast radius
  const topoReasons = [];
  const removedContracts = files
    .filter(
      (f) =>
        String(f.status || "") === "removed" &&
        (String(f.filename || "").endsWith(".proto") ||
          /^(?:abis|contracts|schema|topology)\//.test(String(f.filename || "")))
    )
    .map((f) => String(f.filename));
  if (removedContracts.length > 0) {
    topoReasons.push(`Undefined structural deletion of contract/schema file(s): ${removedContracts.slice(0, 5).join(", ")}.`);
  }
  if (CRITICAL_CONTRACT_REPOS.has(repo) && !isBot) {
    const touchesContract = files.some((f) => /\.(?:proto|json|ts)$/.test(String(f.filename || "")));
    const hasBlastNote = /blast|parity|shared-sdk|shared-contracts|atomic|sync/i.test(`${prTitle}\n${prBody}`);
    if (touchesContract && !hasBlastNote) {
      topoReasons.push(`Contract-plane repo \`${repo}\` modified contract artifacts without documenting cross-repo parity / blast-radius impact.`);
    }
  }
  votes.push({
    arbiter: "arbiter:repo-topology-code-graph",
    domain: ARBITER_DEFINITIONS[2].domain,
    vote: topoReasons.length ? "VETO" : "APPROVE",
    reasons: topoReasons.length ? topoReasons : ["Cross-repo contract parity and blast-radius invariants preserved."],
  });

  // 4. arbiter:audit-engine — 10-layer stability regression, bugfix test guard & test/guard deletion check
  const auditReasons = [];
  const removedTests = files
    .filter((f) => String(f.status || "") === "removed" && TEST_FILE_RE.test(String(f.filename || "")))
    .map((f) => String(f.filename));
  if (removedTests.length > 0) {
    auditReasons.push(`Stability degradation risk: deleted automated test file(s): ${removedTests.slice(0, 5).join(", ")}.`);
  }
  const netTestDeletions = files
    .filter((f) => TEST_FILE_RE.test(String(f.filename || "")))
    .reduce((acc, f) => acc + Math.max(0, Number(f.deletions || 0) - Number(f.additions || 0)), 0);
  if (netTestDeletions >= 40 && !/refactor|replace|consolidat/i.test(`${prTitle}\n${prBody}`)) {
    auditReasons.push(`High net test deletion (${netTestDeletions} lines) without documented test replacement rationale.`);
  }
  for (const f of files) {
    const fname = String(f.filename || "");
    if (fname.endsWith(".pyc") || fname.includes("__pycache__/")) {
      auditReasons.push(`Committed compiled Python artifact detected: \`${fname}\`.`);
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
    auditReasons.push(
      `Bugfix PR modifies runtime code (${modifiedRuntimeFiles.slice(0, 5).join(", ")}) without adding or updating a regression test file (\`*test*\`, \`*spec*\`, \`tests/**\`, \`__tests__/**\`). Add a regression test before merge.`
    );
  }
  votes.push({
    arbiter: "arbiter:audit-engine",
    domain: ARBITER_DEFINITIONS[3].domain,
    vote: auditReasons.length ? "VETO" : "APPROVE",
    reasons: auditReasons.length ? auditReasons : ["Zero stability regression, test/guard deletion, or binary artifact risk detected."],
  });

  // 5. arbiter:executive-specs-docs — Constitutional charter & monotonic METARANG-DOC-REV anti-downgrade
  const docsReasons = [];
  for (const [fp, baseRev] of Object.entries(baseDocRevs)) {
    const headRev = String(headDocRevs[fp] || "");
    if (baseRev && (!headRev || headRev < baseRev)) {
      docsReasons.push(`Monotonic \`METARANG-DOC-REV\` downgrade on \`${fp}\` (head=\`${headRev || "MISSING"}\` < base=\`${baseRev}\`).`);
    }
  }
  for (const f of files) {
    const fname = String(f.filename || "");
    if (fname === "LICENSE" && String(f.status || "") === "removed") {
      docsReasons.push("Constitutional GNU AGPL-3.0 `LICENSE` file cannot be removed.");
    }
    if (/(?:^|\/)README(?:\.[a-z]{2,5})?\.md$/i.test(fname)) {
      const removedRevs = extractRemovedLines(f.patch).map((l) => l.match(DOC_REV_RE)?.[1]).filter(Boolean);
      const addedRevs = extractAddedLines(f.patch).map((l) => l.match(DOC_REV_RE)?.[1]).filter(Boolean);
      if (removedRevs.length > 0) {
        const maxRemoved = removedRevs.sort().at(-1);
        const maxAdded = addedRevs.sort().at(-1) || "";
        if (!maxAdded || maxAdded < maxRemoved) {
          docsReasons.push(`Patch downgrades or removes \`METARANG-DOC-REV\` in \`${fname}\` (removed \`${maxRemoved}\`).`);
        }
      }
    }
  }
  votes.push({
    arbiter: "arbiter:executive-specs-docs",
    domain: ARBITER_DEFINITIONS[4].domain,
    vote: docsReasons.length ? "VETO" : "APPROVE",
    reasons: docsReasons.length ? docsReasons : ["Constitutional charter and monotonic METARANG-DOC-REV preserved."],
  });

  const vetoArbiters = votes.filter((v) => v.vote === "VETO").map((v) => v.arbiter);
  const approvedCount = votes.filter((v) => v.vote === "APPROVE").length;
  const verdict = vetoArbiters.length > 0 ? "VETO" : "APPROVE";
  const allVetoReasons = votes
    .filter((v) => v.vote === "VETO")
    .flatMap((v) => v.reasons.map((r) => `[${v.arbiter}] ${r}`));

  const marker = verdict === "VETO" ? "<!-- METARANG-ARBITRATION-VETO -->" : "<!-- METARANG-ARBITRATION-APPROVED -->";
  const voteRows = votes
    .map(
      (v) =>
        `| \`${v.arbiter}\` | ${v.domain} | ${v.vote === "VETO" ? "⛔ `VETO`" : "✅ `APPROVE`"} | ${v.reasons.join("; ")} |`
    )
    .join("\n");

  const summaryMarkdown = [
    marker,
    `### ⚖️ شورای داوری ۵ داور کنترل‌پلین WORLD-OF-METARANG | 5-Vault Governance Arbitration Council (\`${verdict}\`)`,
    "",
    `- **Check Run:** \`${ARBITRATION_CHECK_NAME}\``,
    `- **Quorum Tally / نتیجه اجماع:** \`${approvedCount}/5 APPROVE\` · \`${vetoArbiters.length}/5 VETO\``,
    verdict === "VETO"
      ? `- **Merge Enforcement:** ⛔ **BLOCKED (\`REQUEST_CHANGES\`)** — Veto cast by ${vetoArbiters.map((a) => `\`${a}\``).join(", ")}.`
      : `- **Merge Enforcement:** ✅ **CLEARED (\`APPROVE\`)** — All 5 control-plane arbiters approved with 0 vetoes.`,
    "",
    "| Arbiter / داور | Domain / حوزه حاکمیتی | Vote / رأی | Rationale / مستندات رأی |",
    "| :--- | :--- | :---: | :--- |",
    voteRows,
  ].join("\n");

  return {
    checkName: ARBITRATION_CHECK_NAME,
    verdict,
    approvedCount,
    vetoCount: vetoArbiters.length,
    vetoArbiters,
    allVetoReasons,
    votes,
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

export async function runPullRequestArbitration(env, payload, helpers, options = {}) {
  const pr = payload?.pull_request;
  const repoSlug = String(payload?.repository?.name || "").trim();
  if (!pr || !repoSlug) {
    return { ok: false, reason: "MISSING_PR_OR_REPO" };
  }

  const org = env.GITHUB_ORG || "WORLD-OF-METARANG";
  const prNumber = Number(pr.number);
  const headSha = pr.head?.sha || "";
  const isBotAuthor = pr.user?.type === "Bot" || String(pr.user?.login || "").endsWith("[bot]") ||
    (pr.labels || []).some((l) => (typeof l === "string" ? l : l?.name) === "automation:auto-merge");

  // 1. Load repo registry (optional, falls back gracefully)
  let repoRegistry = options.repoRegistry || null;
  if (!repoRegistry && typeof helpers.getRepoFile === "function") {
    try {
      const regFile = await helpers.getRepoFile(env, env.HUB_REPO || "task-hub", "schema/repo-registry.json", env.HUB_BRANCH || "main");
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
    await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/labels`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ labels: metaPlan.labelsToAdd }),
    }).catch(() => {});
  }
  if (metaPlan.assigneesToAdd.length > 0) {
    await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/assignees`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ assignees: metaPlan.assigneesToAdd }),
    }).catch(() => {});
  }

  // 3. Gather PR changed files and detect concurrent open-PR file overlaps
  let files = Array.isArray(options.files) ? options.files : [];
  if (!Array.isArray(options.files)) {
    try {
      const fetchedFiles = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls/${prNumber}/files?per_page=100`);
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
              const otherFiles = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/pulls/${other.number}/files?per_page=100`);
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
    prTitle: pr.title || "",
    prBody: pr.body || "",
    prHeadRef: pr.head?.ref || "",
    prLabels: (pr.labels || []).map((l) => (typeof l === "string" ? l : l?.name)).filter(Boolean),
    isBot: isBotAuthor,
    files,
    concurrentOverlaps,
    baseDocRevs: options.baseDocRevs || {},
    headDocRevs: options.headDocRevs || {},
  });

  // 5. Publish deterministic GitHub Check Run (`governance-arbitration-quorum`)
  let checkRunId = null;
  if (headSha) {
    try {
      const cr = await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/check-runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: ARBITRATION_CHECK_NAME,
          head_sha: headSha,
          status: "completed",
          conclusion: evaluation.verdict === "VETO" ? "failure" : "success",
          completed_at: new Date().toISOString(),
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

  // 6. Sync arbitration status label (`arbitration:approved` vs `arbitration:veto`)
  const targetArbLabel = evaluation.verdict === "VETO" ? "arbitration:veto" : "arbitration:approved";
  const staleArbLabel = evaluation.verdict === "VETO" ? "arbitration:approved" : "arbitration:veto";
  await ensureRepoLabelExists(env, helpers, repoSlug, targetArbLabel);
  await helpers.ghFetch(env, `/repos/${org}/${repoSlug}/issues/${prNumber}/labels`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ labels: [targetArbLabel] }),
  }).catch(() => {});
  await helpers.ghFetch(
    env,
    `/repos/${org}/${repoSlug}/issues/${prNumber}/labels/${encodeURIComponent(staleArbLabel)}`,
    { method: "DELETE" }
  ).catch(() => {});

  // 7. Submit formal GitHub PR Review on human-authored PRs (`REQUEST_CHANGES` on VETO, `APPROVE` on 5/5)
  let reviewSubmitted = null;
  if (!isBotAuthor && headSha) {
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
    } catch (err) {
      reviewSubmitted = { error: err?.message || String(err), event: reviewEvent };
    }
  }

  // 8. Dispatch dedicated Bale alert card when ANY arbiter casts VETO
  let baleVetoNotified = false;
  if (evaluation.verdict === "VETO") {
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
      await helpers.notifyBale(
        env,
        `⛔ وتو شورای داوری حاکمیتی (VETO) روی ${repoSlug}#${prNumber}\nداور(ها): ${evaluation.vetoArbiters.join("، ")}\n${evaluation.allVetoReasons.slice(0, 3).join("\n")}\n🔗 ${pr.html_url || ""}`,
        repoSlug,
        { event: "governance_arbitration_veto", pr_number: prNumber }
      ).catch(() => {});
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
    bale_veto_notified: baleVetoNotified,
    ...evaluation,
  };
}
