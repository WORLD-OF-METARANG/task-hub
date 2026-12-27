import {
  processNextQueuedDiscussionTick,
  enqueueStagedMediaDiscussionItem,
  syncCompletedTaskToDiscussionsQueue,
  invalidateQueueIdleCache,
  formatHubIssueRef,
} from "./staged-publication-queue.js";
import {
  shouldFastPruneTaskHubEvent,
  isTooLargeContentsError,
  resolveBlobViaGitTree,
  updateJsonRepoFileWithRetry,
} from "./github-ledger-io.js";
import { handleProjectWebhookEvent } from "./projects-sync.js";
import { normalizeRepoSlug, resolveFanoutTargets, computeProgressRatio, buildMirroredSubIssueBody } from "./fanout-utils.js";
import {
  handleExternalMediaPublish,
  handleMediaWebhookEvent,
  runMediaCronTick,
  invalidateMediaDigestCache,
} from "./media-discussions.js";
import {
  constantTimeEqualSync,
  verifyHmacSha256,
  resolveRepoScienceBranch,
  computeMultiRepoBaseScore,
  computeOptionACappedMultiRepoXp,
  buildXpAwardPayload,
  dispatchXpAwardNotification,
  isValidCitizenId,
  applyAutoClaimToLedgers,
} from "./xp-notify.js";
import { ensureAndApplyIssueTaxonomyLabels } from "./taxonomy-labels.js";
import {
  runPullRequestArbitration,
  handlePullRequestClosedUnblockQueue,
  isOfficialStagePromotionPr,
} from "./arbitration-council.js";
import {
  dispatchPostMergeAlgorithmSync,
  dispatchConstitutionRefreshIfNeeded,
} from "./algorithm-drift-monitor.js";
import {
  isInfraLockedIssue,
  enforceInfraCutoverLockOnClose,
} from "./infra-cutover-lock.js";
import { dispatchBot1001PrResponder } from "./bot-review-dispatcher.js";
import {
  isAccountabilityAppealIssue,
  isAppealSlashCommand,
  handleAccountabilityAppealEvent,
} from "./accountability-appeals.js";
import {
  hasRegressionTestFile,
  didCiCheckRunsPass,
  applyRemediationToAccountabilityLog,
} from "./self-remediation.js";
import {
  buildLatestCheckRunsEndpoint,
  evaluateAutoApproveCheckRuns,
} from "./auto-approve-check-gate.js";
import {
  isVerifiedBot1001User,
  findRegistryRepoEntry,
  hasExistingGovernanceAppApproval,
  evaluateFiveGateAutoApproveCheckRuns,
  evaluateAutoApproveActorPolicy,
} from "./auto-approve-actor-policy.js";
/**
 * WORLD-OF-METARANG Governance & Task Hub Worker (v2.1.0)
 *
 * Authentication: Native GitHub App RS256 JWT -> Installation Access Token (Web Crypto API)
 * Endpoints:
 *   GET  /health                  -> Health check + App auth status
 *   POST /api/publish-hub-issue   -> Publishes READY row from Google Sheets to WORLD-OF-METARANG/task-hub
 *   POST /api/sync-templates      -> Validates parser_keys, archives previous schema, opens Safe Auto-Merge PR
 *   POST /api/dispatch-task       -> Transfers scheduled issue to target repo via GraphQL transferIssue
 *   POST /api/github-webhook      -> Handles:
 *       1) repository.created / repository.transferred -> Zero-Touch Repo Provisioner!
 *       2) issues.edited                               -> Two-way metadata sync
 *       3) issue_comment (/apply, /assign)             -> Active Roster updater
 *       4) pull_request.closed (merged)                -> KPI Q_exec calculation + AI Evaluation archival + Resume Ledger
 */

const GH_API = "https://api.github.com";

const ZERO_TOUCH_CALLER_YML = `# ==============================================================================
# WORLD-OF-METARANG — Unified Zero-Touch Repository Caller (v2.5.0)
# Auto-provisioned by WORLD-OF-METARANG Governance App
# ==============================================================================
name: MetaRang Unified Governance & CI

on:
  pull_request:
    branches: [main, staging]
    types: [opened, edited, synchronize, reopened]
  push:
    branches: [main]
  issues:
    types: [opened, reopened]

concurrency:
  group: metarang-core-\${{ github.workflow }}-\${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: \${{ github.event_name == 'pull_request' }}

# Least-privilege permissions are scoped explicitly per job below.

jobs:
  governance:
    if: github.event_name == 'pull_request'
    permissions:
      contents: read
      issues: read
      pull-requests: write
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-pr-governance.yml@v2

  auto-ci:
    if: github.event_name == 'pull_request'
    permissions:
      contents: read
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-auto-ci.yml@v2

  domain-pr-gates:
    if: github.event_name == 'pull_request'
    permissions:
      contents: read
      issues: read
      pull-requests: write
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-domain-pr-gates.yml@v2

  security-gate:
    if: github.event_name == 'pull_request'
    permissions:
      contents: read
      issues: write
      pull-requests: write
      security-events: write
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-security-gate.yml@v2
    secrets:
      GEMINI_API_KEY: \${{ secrets.GEMINI_API_KEY }}

  arbitration-gate:
    if: github.event_name == 'pull_request'
    permissions:
      contents: read
      pull-requests: read
      checks: write
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-arbitration-gate.yml@v2

  ai-spec-gate:
    if: github.event_name == 'pull_request'
    needs: [governance, security-gate]
    permissions:
      contents: read
      pull-requests: write
      issues: read
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-ai-spec-gate.yml@v2
    with:
      is_hub_tracked: \${{ needs.governance.outputs.is_hub_tracked }}
      linked_issue_number: \${{ needs.governance.outputs.linked_issue_number }}
      linked_issue_repo: \${{ needs.governance.outputs.linked_issue_repo }}
      task_uid: \${{ needs.governance.outputs.task_uid }}
      citizen_id: \${{ needs.governance.outputs.citizen_id }}
    secrets:
      GEMINI_API_KEY: \${{ secrets.GEMINI_API_KEY }}

  semantic-release:
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    permissions:
      contents: write
      issues: write
      pull-requests: write
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-semantic-release.yml@v2

  issue-guard:
    if: github.event_name == 'issues'
    permissions:
      issues: write
    uses: WORLD-OF-METARANG/ci-actions/.github/workflows/reusable-issue-guard.yml@v2
`;

const REQUIRED_CHECKS = [
  "governance / Validate Conventional Title, Citizen-ID, DCO & Hub Metadata",
  "auto-ci / ci-summary-gate",
  "security-gate / security-summary-gate",
  "ai-spec-gate / gemini-spec-hard-gate",
];

// --- Base64URL & GitHub App RS256 JWT Helpers (Web Crypto API) ---
function toBase64Url(bytes) {
  let bin = "";
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function pemToArrayBuffer(pem) {
  const clean = pem
    .replace(/-----BEGIN [A-Z ]+-----/g, "")
    .replace(/-----END [A-Z ]+-----/g, "")
    .replace(/\s+/g, "");
  const bin = atob(clean);
  const buf = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  return buf.buffer;
}

async function createAppJwt(env) {
  const now = Math.floor(Date.now() / 1000);
  const header = toBase64Url(new TextEncoder().encode(JSON.stringify({ alg: "RS256", typ: "JWT" })));
  const payload = toBase64Url(
    new TextEncoder().encode(JSON.stringify({ iat: now - 60, exp: now + 540, iss: String(env.GITHUB_APP_ID) }))
  );
  const signingInput = `${header}.${payload}`;
  const key = await crypto.subtle.importKey(
    "pkcs8",
    pemToArrayBuffer(env.GITHUB_PRIVATE_KEY_PEM),
    { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", key, new TextEncoder().encode(signingInput));
  return `${signingInput}.${toBase64Url(new Uint8Array(sig))}`;
}

let cachedToken = { token: null, expiresAt: 0 };

async function getInstallationToken(env) {
  if (env.GITHUB_TOKEN && !env.GITHUB_APP_ID) return env.GITHUB_TOKEN; // Optional local dev fallback
  const now = Date.now();
  if (cachedToken.token && cachedToken.expiresAt - now > 120_000) {
    return cachedToken.token;
  }
  const jwt = await createAppJwt(env);
  const res = await fetch(`${GH_API}/app/installations/${env.GITHUB_INSTALLATION_ID}/access_tokens`, {
    method: "POST",
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${jwt}`,
      "User-Agent": "WORLD-OF-METARANG-Governance-App/2.1.0",
      "X-GitHub-Api-Version": "2022-11-28",
    },
  });
  const data = await res.json();
  if (!res.ok) throw new Error(`App Token Error ${res.status}: ${JSON.stringify(data)}`);
  cachedToken = { token: data.token, expiresAt: Date.parse(data.expires_at) };
  return data.token;
}

function jsonResp(data, status = 200) {
  return new Response(JSON.stringify(data, null, 2), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}

async function ghFetch(env, path, options = {}) {
  const token = await getInstallationToken(env);
  const res = await fetch(`${GH_API}${path}`, {
    ...options,
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${token}`,
      "User-Agent": "WORLD-OF-METARANG-Governance-App/2.1.0",
      "X-GitHub-Api-Version": "2022-11-28",
      ...(options.headers || {}),
    },
  });
  const text = await res.text();
  let body = null;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    body = text;
  }
  if (!res.ok) {
    throw new Error(`GitHub API ${res.status} on ${path}: ${JSON.stringify(body).slice(0, 350)}`);
  }
  return body;
}

async function ghGraphQL(env, query, variables = {}) {
  const token = await getInstallationToken(env);
  const res = await fetch(`${GH_API}/graphql`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "User-Agent": "WORLD-OF-METARANG-Governance-App/2.1.0",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ query, variables }),
  });
  const data = await res.json();
  if (data.errors) throw new Error(`GraphQL Error: ${JSON.stringify(data.errors)}`);
  return data.data;
}

function verifyApiKey(request, env) {
  const key = request.headers.get("X-API-Key") || "";
  if (!env || !env.WORKER_API_KEY || !key) return false;
  return constantTimeEqualSync(key, env.WORKER_API_KEY);
}

async function verifyGithubSignature(request, env, rawBody) {
  if (!env || !env.GITHUB_WEBHOOK_SECRET) return false;
  const sig = request.headers.get("X-Hub-Signature-256") || "";
  return verifyHmacSha256(rawBody, sig, env.GITHUB_WEBHOOK_SECRET);
}

function utf8ToBase64(text) {
  const bytes = new TextEncoder().encode(text);
  let bin = "";
  const chunkSize = 0x8000;
  for (let i = 0; i < bytes.length; i += chunkSize) {
    bin += String.fromCharCode.apply(null, bytes.subarray(i, i + chunkSize));
  }
  return btoa(bin);
}

function decodeBase64Utf8(b64String) {
  const clean = String(b64String || "").replace(/\s+/g, "");
  const decoded = atob(clean);
  const bytes = new Uint8Array(decoded.length);
  for (let i = 0; i < decoded.length; i++) {
    bytes[i] = decoded.charCodeAt(i);
  }
  return new TextDecoder("utf-8").decode(bytes);
}

const ROUTINE_IGNORED_WEBHOOK_EVENTS = new Set([
  "check_run",
  "check_suite",
  "workflow_job",
  "status",
  "push",
  "deployment",
  "deployment_status",
  "ping",
  "fork",
  "watch",
  "commit_comment",
  "create",
  "delete",
]);

const MEDIA_RELEVANT_WEBHOOK_EVENTS = new Set([
  "star",
  "discussion",
  "discussion_comment",
  "release",
  "issues",
]);

const WEBHOOK_RING_BUFFER_MAX = 256;

function getTaskHubIsolateState() {
  if (!globalThis.__METARANG_TASK_HUB_STATE) {
    globalThis.__METARANG_TASK_HUB_STATE = {
      webhookRing: new Map(),
      autoApproveRing: new Map(),
      queueIdleCache: { etag: "", sha: "", empty: false, checkedAt: 0 },
      mediaDigestCache: { lastDigest: "", checkedAt: 0 },
    };
  }
  return globalThis.__METARANG_TASK_HUB_STATE;
}

function recordRingBuffer(ringMap, key, ttlMs = 15 * 60 * 1000) {
  const now = Date.now();
  const existingExp = ringMap.get(key);
  if (existingExp && existingExp > now) {
    return true; // already seen within TTL
  }
  ringMap.set(key, now + ttlMs);
  if (ringMap.size > WEBHOOK_RING_BUFFER_MAX) {
    const oldestKey = ringMap.keys().next().value;
    if (oldestKey !== undefined) ringMap.delete(oldestKey);
  }
  return false;
}

function isRoutineIgnoredWebhook(event, payload) {
  const evt = String(event || "").trim().toLowerCase();
  if (!evt) return true;
  if (ROUTINE_IGNORED_WEBHOOK_EVENTS.has(evt)) return true;
  if (evt === "workflow_run") {
    return !(payload?.action === "completed" && payload?.workflow_run?.conclusion === "success");
  }
  if (evt === "pull_request") {
    const act = String(payload?.action || "").toLowerCase();
    if (act === "closed" && payload?.pull_request?.merged) return false;
    if (act === "edited") {
      return !(payload?.changes?.body !== undefined || payload?.changes?.base !== undefined);
    }
    return !["opened", "synchronize", "reopened", "closed", "ready_for_review", "assigned", "labeled"].includes(act);
  }
  return false;
}

async function getRepoFile(env, repo, path, branch = "main") {
  let data;
  try {
    data = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/contents/${path}?ref=${branch}`);
  } catch (err) {
    if (!isTooLargeContentsError(err)) throw err;
    const blob = await resolveBlobViaGitTree(env, ghFetch, repo, path, branch);
    return { sha: blob.sha, text: decodeBase64Utf8(blob.content), fetchedVia: "git_blob_fallback" };
  }
  let rawB64 = data?.content || "";
  // GitHub /contents/ omits inline base64 for files > 1 MB (encoding: "none", content: "") or exposes git_url blob pointers -> fetch via Git Blobs API
  if ((!rawB64 || data?.encoding === "none") && (data?.sha || data?.git_url)) {
    const blobSha = data.sha || String(data.git_url).split("/").pop();
    const blob = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/git/blobs/${blobSha}`);
    rawB64 = blob?.content || "";
  }
  return { sha: data.sha, text: decodeBase64Utf8(rawB64) };
}

async function getRepoFileIfChanged(env, repo, path, branch = "main", cachedEtag = "") {
  const token = await getInstallationToken(env);
  const headers = {
    Accept: "application/vnd.github+json",
    Authorization: `Bearer ${token}`,
    "User-Agent": "WORLD-OF-METARANG-Governance-App/2.1.0",
    "X-GitHub-Api-Version": "2022-11-28",
  };
  if (cachedEtag) {
    headers["If-None-Match"] = cachedEtag;
  }
  const res = await fetch(`${GH_API}/repos/${env.GITHUB_ORG}/${repo}/contents/${path}?ref=${branch}`, { headers });
  if (res.status === 304) {
    return { notModified: true, etag: cachedEtag };
  }
  const text = await res.text();
  if (res.status === 403 && isTooLargeContentsError(res.status, text)) {
    const blob = await resolveBlobViaGitTree(env, ghFetch, repo, path, branch);
    return {
      notModified: false,
      etag: res.headers.get("ETag") || "",
      sha: blob.sha,
      text: decodeBase64Utf8(blob.content),
      fetchedVia: "git_blob_fallback",
    };
  }
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!res.ok) {
    throw new Error(`GitHub API ${res.status} on ${path}: ${JSON.stringify(data).slice(0, 350)}`);
  }
  let rawB64 = data?.content || "";
  if ((!rawB64 || data?.encoding === "none") && (data?.sha || data?.git_url)) {
    const blobSha = data.sha || String(data.git_url).split("/").pop();
    const blob = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/git/blobs/${blobSha}`);
    rawB64 = blob?.content || "";
  }
  return {
    notModified: false,
    etag: res.headers.get("ETag") || "",
    sha: data.sha,
    text: decodeBase64Utf8(rawB64),
  };
}

async function putRepoFile(env, repo, path, textContent, message, branch = "main", sha = undefined) {
  return ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/contents/${path}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      content: utf8ToBase64(textContent),
      branch,
      ...(sha ? { sha } : {}),
    }),
  });
}

async function deleteRepoFile(env, repo, path, message, branch = "main", sha) {
  return ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/contents/${path}`, {
    method: "DELETE",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, branch, sha }),
  });
}

async function claimUnclaimedProfileOnMerge(env, githubLogin, citizenId) {
  const cleanLogin = String(githubLogin || "").replace(/^@/, "").trim();
  const cleanCid = String(citizenId || "").trim().toUpperCase();
  if (!cleanLogin || !isValidCitizenId(cleanCid)) {
    return { claimed: false, reason: "invalid_identity" };
  }

  let histFile = null;
  let accFile = null;
  let supFile = null;
  let flatProfileFile = null;
  let legacyUnclaimedFile = null;
  try {
    histFile = await getRepoFile(env, env.HUB_REPO, "ledger/historical-deliveries.json", env.HUB_BRANCH);
  } catch {}
  try {
    accFile = await getRepoFile(env, env.HUB_REPO, "ledger/accountability-log.json", env.HUB_BRANCH);
  } catch {}
  try {
    supFile = await getRepoFile(env, env.HUB_REPO, "ledger/supervisor-reviews.json", env.HUB_BRANCH);
  } catch {}

  const flatProfilePath = `contributors/profiles/${cleanLogin}.md`;
  const targetProfilePath = `contributors/profiles/${cleanCid}.md`;
  const legacyUnclaimedPath = `contributors/profiles/unclaimed/${cleanLogin}.md`;
  if (flatProfilePath.toLowerCase() !== targetProfilePath.toLowerCase()) {
    try {
      flatProfileFile = await getRepoFile(env, env.HUB_REPO, flatProfilePath, env.HUB_BRANCH);
    } catch {}
  }
  try {
    legacyUnclaimedFile = await getRepoFile(env, env.HUB_REPO, legacyUnclaimedPath, env.HUB_BRANCH);
  } catch {}

  const histDoc = histFile ? JSON.parse(histFile.text) : null;
  const accDoc = accFile ? JSON.parse(accFile.text) : null;
  const supDoc = supFile ? JSON.parse(supFile.text) : null;
  const migration = applyAutoClaimToLedgers(cleanLogin, cleanCid, histDoc, accDoc, supDoc);

  if (migration.historicalUpdated > 0 && histFile) {
    histDoc.updated_at = new Date().toISOString();
    await putRepoFile(
      env,
      env.HUB_REPO,
      "ledger/historical-deliveries.json",
      JSON.stringify(histDoc, null, 2) + "\n",
      `chore(claim): bind historical deliveries for @${cleanLogin} to ${cleanCid}`,
      env.HUB_BRANCH,
      histFile.sha
    );
  }

  if (migration.accountabilityUpdated > 0 && accFile) {
    accDoc.updated_at = new Date().toISOString();
    await putRepoFile(
      env,
      env.HUB_REPO,
      "ledger/accountability-log.json",
      JSON.stringify(accDoc, null, 2) + "\n",
      `chore(claim): bind accountability records for @${cleanLogin} to ${cleanCid}`,
      env.HUB_BRANCH,
      accFile.sha
    );
  }

  if (migration.supervisorReviewsUpdated > 0 && supFile) {
    await updateJsonRepoFileWithRetry(env, { getRepoFile, putRepoFile }, {
      repo: env.HUB_REPO,
      path: "ledger/supervisor-reviews.json",
      branch: env.HUB_BRANCH,
      commitMessage: `chore(claim): bind supervisor reviews for @${cleanLogin} to ${cleanCid}`,
      mutate(doc) {
        const res = applyAutoClaimToLedgers(cleanLogin, cleanCid, null, null, doc);
        if (!res.supervisorReviewsUpdated) return { skip: true };
        doc.updated_at = new Date().toISOString();
        return { doc };
      },
    });
  }

  let removedUnclaimedProfile = false;
  if (flatProfileFile && flatProfileFile.sha) {
    await deleteRepoFile(
      env,
      env.HUB_REPO,
      flatProfilePath,
      `chore(claim): migrate flat profile @${cleanLogin} into ${cleanCid}`,
      env.HUB_BRANCH,
      flatProfileFile.sha
    );
    removedUnclaimedProfile = true;
  }
  if (legacyUnclaimedFile && legacyUnclaimedFile.sha) {
    await deleteRepoFile(
      env,
      env.HUB_REPO,
      legacyUnclaimedPath,
      `chore(claim): remove legacy unclaimed profile @${cleanLogin} after ${cleanCid} binding`,
      env.HUB_BRANCH,
      legacyUnclaimedFile.sha
    );
    removedUnclaimedProfile = true;
  }

  return {
    claimed: migration.claimed || removedUnclaimedProfile,
    github_login: cleanLogin,
    citizen_id: cleanCid,
    historical_updated: migration.historicalUpdated,
    accountability_updated: migration.accountabilityUpdated,
    supervisor_reviews_updated: migration.supervisorReviewsUpdated,
    removed_unclaimed_profile: removedUnclaimedProfile,
    migrated_profile_path: targetProfilePath,
  };
}

async function reconcileAccountabilityRemediationOnMerge(
  env,
  {
    taskUids = [],
    targetRepo = "",
    prAuthorLogin = "",
    prUrl = "",
    prNumber = null,
    mergedAt = "",
    hasRegressionTest = false,
    ciPassed = true,
  } = {}
) {
  let dispatchStateDoc = null;
  try {
    const dispFile = await getRepoFile(env, env.HUB_REPO, "ledger/forensic-bug-dispatch-state.json", env.HUB_BRANCH);
    dispatchStateDoc = JSON.parse(dispFile.text);
  } catch {
    dispatchStateDoc = null;
  }

  for (let attempt = 1; attempt <= 4; attempt++) {
    let accFile;
    try {
      accFile = await getRepoFile(env, env.HUB_REPO, "ledger/accountability-log.json", env.HUB_BRANCH);
    } catch {
      return { updatedCount: 0, selfRemediatedCount: 0, peerRemediatedCount: 0, totalForgivenXp: 0, transitions: [] };
    }
    const accDoc = JSON.parse(accFile.text);
    const res = applyRemediationToAccountabilityLog({
      accountabilityDoc: accDoc,
      dispatchStateDoc,
      taskUids,
      targetRepo,
      prAuthorLogin,
      prUrl,
      prNumber,
      mergedAt,
      hasRegressionTest,
      ciPassed,
    });
    if (res.updatedCount === 0) {
      return res;
    }
    accDoc.updated_at = new Date().toISOString();
    const summaryLabel =
      res.selfRemediatedCount > 0
        ? `75% self-remediation forgiveness (+${res.totalForgivenXp} XP forgiven)`
        : `peer remediation recorded (${res.peerRemediatedCount} incident(s))`;
    try {
      await putRepoFile(
        env,
        env.HUB_REPO,
        "ledger/accountability-log.json",
        JSON.stringify(accDoc, null, 2) + "\n",
        `chore(accountability): ${summaryLabel} for ${taskUids.join(", ")}`,
        env.HUB_BRANCH,
        accFile.sha
      );
      return res;
    } catch (err) {
      if (attempt === 4 || !String(err.message || "").includes("409")) throw err;
    }
  }
  return { updatedCount: 0, selfRemediatedCount: 0, peerRemediatedCount: 0, totalForgivenXp: 0, transitions: [] };
}

async function notifyBale(env, text, repoName = "task-hub", meta = {}) {
  if (env.BALE_ROUTER) {
    try {
      await env.BALE_ROUTER.notifyRepo(repoName || env.HUB_REPO || "task-hub", text, meta);
      return { ok: true, transport: "rpc" };
    } catch (err) {
      console.error(JSON.stringify({
        level: "error",
        component: "notify_bale",
        repo: repoName || env.HUB_REPO || "task-hub",
        error: err?.message || String(err),
      }));
    }
  }
  if (!env.BALE_BOT_TOKEN || !env.BALE_CHAT_ID) {
    return { ok: false, transport: "unconfigured" };
  }
  try {
    const resp = await fetch(`https://tapi.bale.ai/bot${env.BALE_BOT_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: env.BALE_CHAT_ID, text }),
    });
    if (!resp.ok) {
      console.error(JSON.stringify({
        level: "error",
        component: "notify_bale_fallback",
        status: resp.status,
        repo: repoName || env.HUB_REPO || "task-hub",
      }));
      return { ok: false, transport: "direct_bale", status: resp.status };
    }
    return { ok: true, transport: "direct_bale", status: resp.status };
  } catch (err) {
    console.error(JSON.stringify({
      level: "error",
      component: "notify_bale_fallback",
      repo: repoName || env.HUB_REPO || "task-hub",
      error: err?.message || String(err),
    }));
    return { ok: false, transport: "direct_bale", error: err?.message || String(err) };
  }
}

// --- Auto-Sync Centralized PR Templates from ci-actions/templates/pr/ ---
async function syncPrTemplatesFromCiActions(env) {
  const ciRepo = "ci-actions";
  const manifestFile = await getRepoFile(env, ciRepo, "templates/pr/manifest.json", "main");
  const manifest = JSON.parse(manifestFile.text);
  const headerMd = (await getRepoFile(env, ciRepo, manifest.legal_header, "main")).text.trim();
  const footerMd = (await getRepoFile(env, ciRepo, manifest.legal_footer, "main")).text.trim();

  const updated = [];
  const unchanged = [];
  for (const [targetRepo, cfg] of Object.entries(manifest.domain_overrides || {})) {
    const domainMd = (await getRepoFile(env, ciRepo, cfg.source, "main")).text.trim();
    const targetPath = cfg.target_path || ".github/PULL_REQUEST_TEMPLATE.md";
    const composed =
      `<!-- AUTO-SYNCED FROM WORLD-OF-METARANG/ci-actions/${cfg.source} — DO NOT EDIT MANUALLY -->\n\n` +
      `${headerMd}\n\n${domainMd}\n\n${footerMd}\n`;

    let existingSha = undefined;
    let existingText = "";
    try {
      const existing = await getRepoFile(env, targetRepo, targetPath, "main");
      existingSha = existing.sha;
      existingText = existing.text;
    } catch {}

    if (existingText.replace(/\r\n/g, "\n").trim() === composed.replace(/\r\n/g, "\n").trim()) {
      unchanged.push(targetRepo);
      continue;
    }

    await putRepoFile(
      env,
      targetRepo,
      targetPath,
      composed,
      "chore(governance): auto-sync domain PR template from ci-actions/templates/pr",
      "main",
      existingSha
    );
    updated.push(targetRepo);
  }
  return { status: "pr_templates_synced", updated, unchanged };
}

// --- Dual-Channel Task Parser & Scoring Matrix Calculator (Google Sheets + Direct GitHub Issues) ---
function parseIssueFormFields(body) {
  const sections = {};
  const lines = (body || "").replace(/\r\n/g, "\n").split("\n");
  let currentKey = null;
  let buf = [];
  const flush = () => {
    if (currentKey !== null) {
      const val = buf.join("\n").trim();
      if (val && val !== "_No response_") sections[currentKey] = val;
    }
  };
  for (const line of lines) {
    const m = line.match(/^###\s+(.+)$/);
    if (m) {
      flush();
      currentKey = m[1].trim();
      buf = [];
    } else if (currentKey !== null) {
      buf.push(line);
    }
  }
  flush();
  return sections;
}

function findFormField(sections, pattern) {
  for (const [k, v] of Object.entries(sections)) {
    if (pattern.test(k)) return v;
  }
  return "";
}

function resolveScienceAndPlatform(targetRepo, labels, repoRegistry) {
  const repos = repoRegistry?.repositories || [];
  const found = repos.find((r) => r.name === targetRepo);
  let branch = found?.science_branch || "";

  if (!branch) {
    const lbls = new Set(labels);
    const rn = (targetRepo || "").toLowerCase();
    if (lbls.has("domain:ui-ux") || rn === "ui-ux") branch = "ui-ux-design-systems";
    else if (lbls.has("domain:frontend") || /(web|react|next|front)/.test(rn)) branch = "frontend-engineering";
    else if (lbls.has("domain:3d") || lbls.has("domain:unity") || /(3d|unity|world-3d)/.test(rn)) branch = "3d-spatial-unity";
    else if (lbls.has("domain:blockchain") || /(contract|token-|defi|dao|blockchain)/.test(rn)) branch = "blockchain-cryptography";
    else if (lbls.has("domain:security") || lbls.has("domain:devops") || /(security|ci-actions)/.test(rn)) branch = "devops-cybersecurity";
    else if (lbls.has("domain:ai") || /(ai-|mcp)/.test(rn)) branch = "ai-agents-mcp";
    else branch = "backend-distributed";
  }

  let platformKey = "backend_3d";
  if (branch === "ui-ux-design-systems" || branch === "frontend-engineering") {
    platformKey = "ui_content";
  } else if (branch === "blockchain-cryptography" || branch === "devops-cybersecurity") {
    platformKey = "security_blockchain";
  }
  return { scienceBranch: branch, platformKey };
}

async function handleHubIssueSync(env, issue, action, sender) {
  if (!issue || issue.pull_request) return { status: "ignored", reason: "not_an_issue" };
  if (action === "edited" && sender?.type === "Bot") {
    return { status: "ignored", reason: "bot_edit_loop_guard" };
  }
  if (action === "labeled" && issue.created_at) {
    const ageMs = Date.now() - Date.parse(issue.created_at);
    if (!Number.isNaN(ageMs) && ageMs < 20000) {
      return { status: "ignored", reason: "initial_label_race_guard" };
    }
  }

  const body = issue.body || "";
  const title = issue.title || "";
  const labels = (issue.labels || []).map((l) => (typeof l === "string" ? l : l.name)).filter(Boolean);

  const metaMatch = body.match(/<!--\s*METARANG-HUB-META\s*(\{[\s\S]*?\})\s*-->/);
  let existingMeta = null;
  if (metaMatch) {
    try {
      existingMeta = JSON.parse(metaMatch[1]);
    } catch {}
  }

  const sections = parseIssueFormFields(body);

  // 1. Extract Task-UID
  const placeholders = new Set(["TASK-UID-HERE", "BE-TASK", "FE-TASK", "UI-TASK", "3D-TASK", "SEC-TASK", "AI-TASK", "EPIC", "EPIC-TASK"]);
  let taskUid = (existingMeta?.task_uid || "").trim().toUpperCase();
  if (!taskUid) {
    const rawUid = findFormField(sections, /task\s*uid|epic\s*uid|شناسه یکتای تسک|شناسه اپیک/i);
    const mUid = rawUid.match(/[A-Z0-9][A-Z0-9-]{2,31}/i);
    if (mUid) taskUid = mUid[0].toUpperCase();
  }
  if (!taskUid) {
    const mTitle = title.match(/\[([A-Z0-9][A-Z0-9-]{2,31})\]/i);
    if (mTitle && !placeholders.has(mTitle[1].toUpperCase())) {
      taskUid = mTitle[1].toUpperCase();
    }
  }
  if (!taskUid || placeholders.has(taskUid)) {
    return { status: "ignored", reason: "no_valid_task_uid" };
  }

  // 2. Extract Target Repo
  let targetRepo = normalizeRepoSlug(existingMeta?.target_repo || "", env.GITHUB_ORG);
  if (!targetRepo) {
    const rawRepo = findFormField(sections, /مخزن|target_repo|target repo/i).split(/\s+/)[0] || "";
    targetRepo = rawRepo.replace(/^`|`$/g, "").trim();
  }
  if (!targetRepo) {
    const targetLbl = labels.find((l) => l.startsWith("target:"));
    if (targetLbl) targetRepo = targetLbl.slice("target:".length).trim();
  }
  if (!targetRepo) {
    if (labels.includes("domain:ui-ux")) targetRepo = "ui-ux";
    else if (labels.includes("domain:3d")) targetRepo = "assets-3d-models";
    else targetRepo = env.HUB_REPO;
  }

  // 3. Extract Tier
  let tier = (existingMeta?.tier || "").trim();
  if (!tier) {
    const rawTier = findFormField(sections, /سطح علمی|tier/i);
    const mTier = rawTier.match(/(L[1-4]-[a-z]+)/i);
    if (mTier) tier = mTier[1];
  }
  if (!tier) {
    const tierLbl = labels.find((l) => /^tier:L[1-4]-/i.test(l));
    if (tierLbl) tier = tierLbl.slice("tier:".length);
  }
  if (!tier) tier = "L2-standard";

  // 4. Load Scoring Matrix & Repo Registry from task-hub (Single Source of Truth)
  const [matrixFile, regFile, tasksFile] = await Promise.all([
    getRepoFile(env, env.HUB_REPO, "schema/scoring-matrix.json", env.HUB_BRANCH),
    getRepoFile(env, env.HUB_REPO, "schema/repo-registry.json", env.HUB_BRANCH),
    getRepoFile(env, env.HUB_REPO, "ledger/tasks-index.json", env.HUB_BRANCH),
  ]);
  const matrix = JSON.parse(matrixFile.text);
  const repoRegistry = JSON.parse(regFile.text);
  const tasksIdx = JSON.parse(tasksFile.text);

  let taxonomyLabelResult = null;
  if (action === "opened" || action === "edited") {
    taxonomyLabelResult = await ensureAndApplyIssueTaxonomyLabels(
      env,
      issue,
      repoRegistry,
      existingMeta,
      MEDIA_HELPERS
    ).catch((err) => ({ applied: false, error: err?.message || String(err) }));
    if (taxonomyLabelResult?.desiredLabels?.length) {
      for (const lbl of taxonomyLabelResult.desiredLabels) {
        if (!labels.includes(lbl)) labels.push(lbl);
      }
      if (taxonomyLabelResult.targetRepo && targetRepo === env.HUB_REPO) {
        targetRepo = taxonomyLabelResult.targetRepo;
      }
    }
  }

  const { scienceBranch, platformKey } = resolveScienceAndPlatform(targetRepo, labels, repoRegistry);

  const techKey = labels.includes("tech:proposal")
    ? "tech:proposal"
    : labels.includes("tech:modern")
      ? "tech:modern"
      : "tech:aligned";

  const epicUid = (existingMeta?.epic_uid || (taskUid.match(/^(EP-\d+)/i)?.[1] || "")).toUpperCase();
  const crossKey =
    labels.includes("cross:multi-repo") || labels.includes("type:epic")
      ? "multi_repo"
      : labels.includes("cross:dual-repo")
        ? "dual_repo"
        : "single_repo";

  const bLevel = Number(matrix.B_level?.[tier] ?? 250);
  const wTech = Number(matrix.W_tech?.[techKey] ?? 0);
  const wPlatform = Number(matrix.W_platform?.[platformKey] ?? 0.25);
  const wCross = Number(matrix.W_cross?.[crossKey] ?? 0);
  const computedBaseScore = Math.round(bLevel * (1 + wTech + wPlatform + wCross));

  const useExplicit = existingMeta && Number(existingMeta.base_score) > 0 && action === "opened";
  const baseScore = useExplicit ? Number(existingMeta.base_score) : computedBaseScore;

  const stageLbl = labels.find((l) => l.startsWith("stage:"));
  const stage = stageLbl ? stageLbl.slice("stage:".length) : (existingMeta?.depends_on ? "blocked" : "scheduled");
  const dependsOn = existingMeta?.depends_on
    ? String(existingMeta.depends_on).split(",").map((s) => s.trim()).filter(Boolean)
    : [];

  // 5. Upsert into ledger/tasks-index.json (Idempotent)
  tasksIdx.tasks = tasksIdx.tasks || [];
  const prevIdx = tasksIdx.tasks.findIndex((t) => (t.task_uid || "").toUpperCase() === taskUid);
  const prevEntry = prevIdx >= 0 ? tasksIdx.tasks[prevIdx] : null;
  const newEntry = {
    task_uid: taskUid,
    epic_uid: epicUid,
    target_repo: targetRepo,
    science_branch: scienceBranch,
    tier,
    base_score: baseScore,
    template_version: existingMeta?.template_version || matrix.schema_version || "v2.1.0",
    stage,
    sla_due: existingMeta?.sla_due || prevEntry?.sla_due || "",
    depends_on: dependsOn.length ? dependsOn : (prevEntry?.depends_on || []),
    issue_number: issue.number,
    issue_url: issue.html_url,
    source: existingMeta ? (prevEntry?.source || "google-sheets") : "github-issue",
  };

  const changed = !prevEntry || JSON.stringify(prevEntry) !== JSON.stringify(newEntry);
  if (changed) {
    await updateJsonRepoFileWithRetry(env, { getRepoFile, putRepoFile }, {
      repo: env.HUB_REPO,
      path: "ledger/tasks-index.json",
      branch: env.HUB_BRANCH,
      commitMessage: `chore(ledger): register/update task ${taskUid} (${baseScore} XP, ${targetRepo})`,
      mutate(doc) {
        doc.tasks = Array.isArray(doc.tasks) ? doc.tasks : [];
        const curIdx = doc.tasks.findIndex((t) => (t.task_uid || "").toUpperCase() === taskUid);
        if (curIdx >= 0) doc.tasks[curIdx] = newEntry;
        else doc.tasks.push(newEntry);
        doc.updated_at = new Date().toISOString();
        return { doc };
      },
    });
  }

  // 6. For direct GitHub Issues without METARANG-HUB-META, inject metadata & post scoring breakdown
  if (!existingMeta) {
    const injectedMeta = {
      task_uid: taskUid,
      epic_uid: epicUid,
      target_repo: targetRepo,
      science_branch: scienceBranch,
      tier,
      base_score: baseScore,
      template_version: matrix.schema_version || "v2.1.0",
      sla_due: "",
      source: "github-issue",
    };
    const updatedBody = `<!-- METARANG-HUB-META ${JSON.stringify(injectedMeta)} -->\n\n${body}`;
    await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues/${issue.number}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ body: updatedBody }),
    });

    const commentBody = [
      "<!-- METARANG-HUB-SCORING -->",
      "### 🧮 ثبت خودکار در دفتر کل تسک‌ها و محاسبه امتیاز پایه (`scoring-matrix.json`)",
      "",
      "| شناسه تسک | مخزن مقصد | شاخه علمی | سطح (`B_level`) | ضرایب (`W_tech + W_platform + W_cross`) | امتیاز پایه (`S_task`) |",
      "| :--- | :--- | :--- | :---: | :---: | :---: |",
      `| \`${taskUid}\` | \`${targetRepo}\` | \`${scienceBranch}\` | \`${tier}\` (${bLevel}) | \`${wTech} + ${wPlatform} + ${wCross}\` | **${baseScore} XP** |`,
      "",
      "> ثبت‌شده به‌صورت خودکار در `ledger/tasks-index.json`. افزودن لیبل‌های `tech:modern`، `tech:proposal`، `cross:dual-repo` یا `cross:multi-repo` امتیاز پایه را به‌صورت خودکار به‌روزرسانی می‌کند.",
    ].join("\n");

    const existingIssueComments = await ghFetch(
      env,
      `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues/${issue.number}/comments?per_page=50`
    );
    const prevScoringComment = Array.isArray(existingIssueComments)
      ? existingIssueComments.find((c) => (c.body || "").includes("<!-- METARANG-HUB-SCORING -->"))
      : null;
    if (prevScoringComment) {
      await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues/comments/${prevScoringComment.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ body: commentBody }),
      });
    } else {
      await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues/${issue.number}/comments`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ body: commentBody }),
      });
    }

    if (action === "opened") {
      await notifyBale(
        env,
        `📌 تسک جدید در WORLD-OF-METARANG/task-hub ثبت شد:\n${title}\nشناسه: ${taskUid} | مخزن مقصد: ${targetRepo}\nامتیاز پایه: ${baseScore} XP (${tier})\nلینک: ${issue.html_url}`,
        targetRepo,
        { event: "task_registered", task_uid: taskUid }
      );
    }
  }

  if (action === "opened") {
    const cleanFa = title.replace(/\|\s*رزومه.*$/i, "").replace(/^\[[^\]]+\]\s*/, "").trim() || taskUid;
    const repoEntry = (repoRegistry?.repositories || []).find(
      (r) => String(r.name || r.repo_slug || "").toLowerCase() === String(targetRepo || "").toLowerCase()
    ) || null;
    await enqueueStagedMediaDiscussionItem(env, MEDIA_HELPERS, {
      canonicalId: `TASK:${taskUid}`,
      categorySlug: "tasks",
      eventKind: "TASK_REGISTERED",
      badgePrefix: "OPEN TASK",
      uid: taskUid,
      epicUid,
      tier,
      scienceBranch,
      targetRepo,
      sharedRepos: existingMeta?.shared_repos || "",
      repoEntry,
      issueBody: body,
      titleEn: `${cleanFa} — ${targetRepo} (${tier})`,
      titleFa: `[${taskUid}] ${cleanFa}`,
      baseScore,
      sourceUrl: issue.html_url,
    }).catch(() => {});
  }

  return {
    status: changed ? "task_indexed" : "task_unchanged",
    task_uid: taskUid,
    target_repo: targetRepo,
    science_branch: scienceBranch,
    base_score: baseScore,
  };
}

// --- 1. Publish Task from Google Sheets to Hub ---
async function handlePublishHubIssue(request, env) {
  if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
  const p = await request.json();
  if (p.hub_issue_url) {
    return jsonResp({ status: "skipped", reason: "already_published", url: p.hub_issue_url });
  }

  const cleanTargetRepo = normalizeRepoSlug(p.target_repo, env.GITHUB_ORG) || env.HUB_REPO;
  const cleanDeps = String(p.depends_on || "").trim();
  const hasActiveDeps = Boolean(cleanDeps && cleanDeps.toUpperCase() !== "NONE");

  const labels = [
    p.domain ? `domain:${p.domain}` : null,
    p.tier ? `tier:${p.tier}` : null,
    p.tech_status || "tech:aligned",
    cleanTargetRepo ? `target:${cleanTargetRepo}` : null,
    hasActiveDeps ? "stage:blocked" : "stage:scheduled",
    "track:open-source",
  ].filter(Boolean);

  const meta = {
    task_uid: p.task_uid,
    epic_uid: p.epic_uid || "",
    target_repo: cleanTargetRepo,
    shared_repos: p.shared_repos || "",
    fanout_mode: p.fanout_mode || "SINGLE_REPO",
    domain: p.domain,
    tier: p.tier,
    base_score: Number(p.base_score || 0),
    template_version: p.template_version || "v2.2.0",
    sla_due: p.sla_due || "",
    depends_on: hasActiveDeps ? cleanDeps : "",
  };

  const body = [
    `<!-- METARANG-HUB-META ${JSON.stringify(meta)} -->`,
    "",
    "| شناسه تسک | مخزن مقصد | سطح علمی | امتیاز پایه (`S_task`) | نسخه تمپلیت | مهلت SLA |",
    "| :--- | :--- | :---: | :---: | :---: | :---: |",
    `| \`${meta.task_uid}\` | \`${meta.target_repo}\` | \`${meta.tier}\` | **${meta.base_score}** | \`${meta.template_version}\` | ${meta.sla_due || "-"} |`,
    "",
    p.body_markdown || "",
  ].join("\n");

  const rawTitle = String(p.title || "").trim();
  const finalTitle = rawTitle.replace(/\u200c/g, " ").includes("رزومه بین الملل متن باز")
    ? rawTitle
    : `${rawTitle} | رزومه بین الملل متن باز`;
  const created = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: finalTitle, body, labels }),
  });

  await notifyBale(
    env,
    `📌 تسک جدید در WORLD-OF-METARANG/task-hub ثبت شد:\n${p.title}\nمخزن مقصد: ${p.target_repo}\nامتیاز پایه: ${meta.base_score}\nلینک: ${created.html_url}`,
    p.target_repo || env.HUB_REPO,
    { event: "task_published", task_uid: meta.task_uid || p.task_uid || "" }
  );

  return jsonResp({ status: "published", issue_number: created.number, hub_issue_url: created.html_url });
}

// --- 2. Template Versioning, Archive & Safe Auto-Merge PR Engine ---
async function handleSyncTemplates(request, env) {
  if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
  const incoming = await request.json();
  const newVer = incoming.schema_version || `v2.1.${Date.now()}`;

  // Conflict Guard: ensure every template preserves protected parser keys
  for (const tpl of incoming.templates || []) {
    const pkeys = new Set((tpl.fields || []).map((f) => f.parser_key || f.id));
    if (!pkeys.has("task_uid") || !pkeys.has("mandatory_spec")) {
      return jsonResp(
        { error: `Conflict Guard Blocked Sync: Template '${tpl.id}' must retain protected parser keys (task_uid, mandatory_spec).` },
        422
      );
    }
  }

  // Read current schema & manifest from main
  const currentSchemaFile = await getRepoFile(env, env.HUB_REPO, "schema/template-schema.json", env.HUB_BRANCH);
  const currentSchema = JSON.parse(currentSchemaFile.text);
  const oldVer = currentSchema.schema_version || "v2.1.0";

  const manifestFile = await getRepoFile(env, env.HUB_REPO, "schema/versions-manifest.json", env.HUB_BRANCH);
  const manifest = JSON.parse(manifestFile.text);

  // Create safe automation branch from main
  const mainRef = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/git/ref/heads/${env.HUB_BRANCH}`);
  const branchName = `automation/sync-templates-${newVer.replace(/[^a-zA-Z0-9._-]/g, "-")}-${Date.now().toString().slice(-4)}`;
  await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/git/refs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: `refs/heads/${branchName}`, sha: mainRef.object.sha }),
  });

  // Step A: Archive previous template schema version
  const archivePath = `schema/templates-archive/${oldVer}-${Date.now().toString().slice(-4)}/template-schema.json`;
  await putRepoFile(
    env,
    env.HUB_REPO,
    archivePath,
    currentSchemaFile.text,
    `chore(templates): archive previous schema ${oldVer} prior to ${newVer}`,
    branchName
  );

  // Step B: Update active schema/template-schema.json
  await putRepoFile(
    env,
    env.HUB_REPO,
    "schema/template-schema.json",
    JSON.stringify(incoming, null, 2),
    `feat(templates): update template-schema to ${newVer} from Google Sheets`,
    branchName,
    currentSchemaFile.sha
  );

  // Step C: Update schema/versions-manifest.json
  manifest.current_version = newVer;
  manifest.history = manifest.history || [];
  manifest.history.push({
    version: newVer,
    previous_archived_at: archivePath,
    synced_at: new Date().toISOString(),
  });
  await putRepoFile(
    env,
    env.HUB_REPO,
    "schema/versions-manifest.json",
    JSON.stringify(manifest, null, 2),
    `chore(templates): register version ${newVer} in versions-manifest`,
    branchName,
    manifestFile.sha
  );

  // Step D: Open Pull Request + add `automation:auto-merge` label + enable GitHub Auto-Merge (Squash)
  const pr = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/pulls`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: `feat(templates): auto-sync schema ${newVer} & archive ${oldVer}`,
      head: branchName,
      base: env.HUB_BRANCH,
      body: `Automated Template Sync from Google Sheets.\n- Previous version \`${oldVer}\` archived at \`${archivePath}\`\n- Conflict Guard passed.\n- Will auto-merge cleanly once Dry-Run YAML validation passes.`,
    }),
  });

  await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues/${pr.number}/labels`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ labels: ["automation:auto-merge"] }),
  });

  // Enable auto-merge via GraphQL (squashes automatically once Dry-Run CI succeeds)
  let autoMergeEnabled = false;
  try {
    await ghGraphQL(
      env,
      `mutation($prId: ID!) { enablePullRequestAutoMerge(input: { pullRequestId: $prId, mergeMethod: SQUASH }) { pullRequest { number } } }`,
      { prId: pr.node_id }
    );
    autoMergeEnabled = true;
  } catch (e) {
    console.log("Auto-merge note (falls back to direct merge if branch protection has no required checks yet):", e.message);
  }

  return jsonResp({
    status: "pr_opened",
    version: newVer,
    archived_previous: archivePath,
    pr_url: pr.html_url,
    auto_merge_enabled: autoMergeEnabled,
  });
}

// --- 3. Transparent 39-Repo Sub-Issue Fan-Out Engine (Idempotent + BaleRouterRPC Integrated) ---
async function handleDispatchTask(request, env) {
  if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
  const {
    issue_number,
    target_repo = "",
    shared_repos = "",
    fanout_mode = "SINGLE_REPO",
    target_directory = "",
  } = await request.json();

  const [hubIssue, regFile, tasksFile] = await Promise.all([
    ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues/${Number(issue_number)}`),
    getRepoFile(env, env.HUB_REPO, "schema/repo-registry.json", env.HUB_BRANCH),
    getRepoFile(env, env.HUB_REPO, "ledger/tasks-index.json", env.HUB_BRANCH),
  ]);
  const repoRegistry = JSON.parse(regFile.text);
  const tasksIdx = JSON.parse(tasksFile.text);

  let parentMeta = {};
  const metaMatch = (hubIssue.body || "").match(/<!--\s*METARANG-HUB-META\s*(\{[\s\S]*?\})\s*-->/);
  if (metaMatch) {
    try {
      parentMeta = JSON.parse(metaMatch[1]);
    } catch {}
  }
  const taskUid = (
    parentMeta.task_uid ||
    (hubIssue.title || "").match(/\[([A-Z0-9][A-Z0-9-]{2,31})\]/i)?.[1] ||
    `HUB-${hubIssue.number}`
  ).toUpperCase();
  parentMeta.task_uid = taskUid;

  const peerList = resolveFanoutTargets({
    targetRepo: target_repo || parentMeta.target_repo || "",
    sharedRepos: shared_repos || parentMeta.shared_repos || "",
    fanoutMode: fanout_mode || parentMeta.fanout_mode || "SINGLE_REPO",
    hubRepo: env.HUB_REPO,
    orgName: env.GITHUB_ORG,
    repoRegistry,
  });

  const includesHubAsTarget =
    normalizeRepoSlug(target_repo || parentMeta.target_repo, env.GITHUB_ORG) === env.HUB_REPO ||
    String(shared_repos || parentMeta.shared_repos || "")
      .split(/[,;\s]+/)
      .some((x) => normalizeRepoSlug(x, env.GITHUB_ORG) === env.HUB_REPO);

  const mirrored = [];
  const mirroredDetails = [];
  const dispatchErrors = [];

  for (const repoSlug of peerList) {
    try {
      // Idempotency Check: reuse existing open/closed sub-issue for this task_uid if already mirrored
      const existingList = await ghFetch(
        env,
        `/repos/${env.GITHUB_ORG}/${repoSlug}/issues?state=all&per_page=30`
      );
      const alreadyMirrored = Array.isArray(existingList)
        ? existingList.find(
            (it) =>
              !it.pull_request &&
              ((it.title || "").toUpperCase().includes(`[${taskUid}]`) ||
                (it.body || "").includes(`"parent_hub_issue":${hubIssue.number}`))
          )
        : null;

      if (alreadyMirrored) {
        mirrored.push(alreadyMirrored.html_url);
        mirroredDetails.push({ repo: repoSlug, url: alreadyMirrored.html_url, reused: true });
        continue;
      }

      const mirrorBody = buildMirroredSubIssueBody({
        hubRepo: env.HUB_REPO,
        orgName: env.GITHUB_ORG,
        hubIssue,
        parentMeta,
        repoSlug,
        peerList,
        fanoutMode: fanout_mode || parentMeta.fanout_mode || (peerList.length > 1 ? "SPLIT_PER_REPO" : "SINGLE_REPO"),
        targetDirectory: target_directory,
      });

      const inheritedAssignees = Array.isArray(hubIssue.assignees)
        ? hubIssue.assignees.map((a) => a?.login).filter(Boolean)
        : (parentMeta.assignee_github ? [String(parentMeta.assignee_github).replace(/^@/, "").trim()] : []);
      const issuePayload = {
        title: `${hubIssue.title}`,
        body: mirrorBody,
      };
      if (inheritedAssignees.length > 0) {
        issuePayload.assignees = inheritedAssignees;
      }
      const createdPeer = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoSlug}/issues`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(issuePayload),
      });
      mirrored.push(createdPeer.html_url);
      mirroredDetails.push({ repo: repoSlug, url: createdPeer.html_url, reused: false });
    } catch (err) {
      dispatchErrors.push({ repo: repoSlug, error: err?.message || String(err) });
    }
  }

  const totalRepoUnits = Math.max(1, mirrored.length + (includesHubAsTarget ? 1 : 0));
  const initialProgressRatio = computeProgressRatio(0, totalRepoUnits);

  // Persist stage, mirrored_issues & progress_ratio into ledger/tasks-index.json (with bounded 409 retry)
  await updateJsonRepoFileWithRetry(env, { getRepoFile, putRepoFile }, {
    repo: env.HUB_REPO,
    path: "ledger/tasks-index.json",
    branch: env.HUB_BRANCH,
    commitMessage: `chore(ledger): record sub-issue fan-out for ${taskUid} (${initialProgressRatio})`,
    mutate(doc) {
      const idxPos = (doc.tasks || []).findIndex((t) => (t.task_uid || "").toUpperCase() === taskUid);
      if (idxPos < 0) return { skip: true };
      doc.tasks[idxPos].stage = "dispatched";
      doc.tasks[idxPos].fanout_mode = fanout_mode || parentMeta.fanout_mode || "SINGLE_REPO";
      doc.tasks[idxPos].mirrored_issues = mirrored;
      doc.tasks[idxPos].progress_ratio = initialProgressRatio;
      doc.updated_at = new Date().toISOString();
      return { doc };
    },
  });

  // Mark master issue as approved & dispatched
  await ghFetch(env, `/repos/${env.GITHUB_ORG}/${env.HUB_REPO}/issues/${hubIssue.number}/labels`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ labels: ["status:approved", "stage:dispatched"] }),
  }).catch(() => {});

  // Notify Central Tasks Channel & Targeted Working Groups via BaleRouterRPC.notifySubIssueFanout
  if (env.BALE_ROUTER && typeof env.BALE_ROUTER.notifySubIssueFanout === "function") {
    await env.BALE_ROUTER.notifySubIssueFanout({
      task_uid: taskUid,
      title: hubIssue.title,
      fanout_mode: fanout_mode || parentMeta.fanout_mode || "SPLIT_PER_REPO",
      hub_issue_url: hubIssue.html_url,
      mirrored: mirroredDetails,
    }).catch((e) => console.error("notifySubIssueFanout RPC error:", e?.message || e));
  } else {
    await notifyBale(
      env,
      `🚀 تسک ${taskUid} با حفظ ایشوی مادر در task-hub به ${mirrored.length} مخزن مقصد توزیع شد:\n${hubIssue.title}\nایشوهای همگام: ${mirrored.join(" | ") || hubIssue.html_url}`,
      normalizeRepoSlug(target_repo, env.GITHUB_ORG) || env.HUB_REPO,
      { event: "sub_issue_fanout", task_uid: taskUid }
    );
  }

  return jsonResp({
    status: "dispatched_mirrored",
    task_uid: taskUid,
    hub_issue_url: hubIssue.html_url,
    target_issue_url: mirrored[0] || hubIssue.html_url,
    mirrored_issues: mirrored,
    mirrored_details: mirroredDetails,
    progress_ratio: initialProgressRatio,
    errors: dispatchErrors,
  });
}

// --- 4. Zero-Touch Repo Provisioner (Auto-configures every new/transferred repo!) ---
async function provisionNewOrTransferredRepo(env, repoObj) {
  const repoName = repoObj.name;
  if (repoName === ".github" || repoName === env.HUB_REPO) return { skipped: true };
  const defaultBranch = repoObj.default_branch || "main";

  // 1) Enforce Squash, Auto-Merge & Delete Branch on Merge
  await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      allow_squash_merge: true,
      allow_merge_commit: false,
      allow_rebase_merge: false,
      allow_auto_merge: true,
      delete_branch_on_merge: true,
    }),
  });

  // 2) Inject thin caller `.github/workflows/metarang-core.yml` if missing
  let existingSha = undefined;
  try {
    const existing = await getRepoFile(env, repoName, ".github/workflows/metarang-core.yml", defaultBranch);
    existingSha = existing.sha;
  } catch {
    // Not present yet
  }
  if (!existingSha) {
    await putRepoFile(
      env,
      repoName,
      ".github/workflows/metarang-core.yml",
      ZERO_TOUCH_CALLER_YML,
      "ci(governance): auto-provision WORLD-OF-METARANG zero-touch caller v2.1.0",
      defaultBranch
    );
  }

  // 3) Lock Branch Protection on `main` (1 approving review + 3 Hard Gates)
  await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/branches/${defaultBranch}/protection`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      required_status_checks: { strict: true, contexts: REQUIRED_CHECKS },
      enforce_admins: false,
      required_pull_request_reviews: {
        dismiss_stale_reviews: true,
        require_code_owner_reviews: false,
        required_approving_review_count: 1,
      },
      restrictions: null,
      required_linear_history: true,
      allow_force_pushes: false,
      allow_deletions: false,
    }),
  }).catch(() => {});

  await notifyBale(
    env,
    `🛡️ مخزن ${env.GITHUB_ORG}/${repoName} به‌صورت خودکار (Zero-Touch) تحت استانداردهای CI، امنیت و قفل برنچ main پیکربندی شد.`
  );
  return { provisioned: repoName };
}

// --- 5. GitHub App Organization Webhook Handler ---
async function handleVerifiedIssueClosedXp(env, payload) {
  const issue = payload.issue || {};
  const repoName = payload.repository?.name || "";
  if (!repoName || issue.pull_request || issue.state_reason === "not_planned") {
    return null;
  }

  const labelNames = (Array.isArray(issue.labels) ? issue.labels : []).map((l) =>
    String(typeof l === "string" ? l : l?.name || "").trim().toLowerCase()
  );
  const blockedLabels = new Set(["legacy:archived", "duplicate", "invalid", "wontfix"]);
  if (labelNames.some((l) => blockedLabels.has(l))) {
    return null;
  }
  const hasVerifiedLabel = labelNames.some((l) =>
    l === "stage:completed" || l === "verified" || l === "xp:verified"
  );
  if (!hasVerifiedLabel) {
    return null;
  }

  const body = issue.body || "";
  let issueMeta = {};
  const metaMatch = body.match(/<!--\s*METARANG-HUB-META\s*(\{[\s\S]*?\})\s*-->/);
  if (metaMatch) {
    try {
      issueMeta = JSON.parse(metaMatch[1]);
    } catch {}
  }

  const titleUidMatch = String(issue.title || "").match(/\[((?:EP|MR)-[A-Z0-9-]+)\]/i);
  const taskUid = String(issueMeta.task_uid || (titleUidMatch ? titleUidMatch[1] : "")).trim().toUpperCase();
  if (!taskUid) {
    return null;
  }

  // Extract Citizen-ID from issue body, issue comments, or applicants-log.json
  let citizenId = "";
  const bodyCid = body.match(/\*?\*?Citizen-ID:?\*?\*?:?\s*`?(HM-\d{4,10})`?/i) || body.match(/\b(HM-\d{4,10})\b/i);
  if (bodyCid && isValidCitizenId(bodyCid[1])) {
    citizenId = bodyCid[1].toUpperCase();
  }

  let githubLogin =
    issue.assignee?.login ||
    (Array.isArray(issue.assignees) && issue.assignees[0]?.login) ||
    "";

  if (!citizenId) {
    try {
      const comments = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/issues/${issue.number}/comments`);
      if (Array.isArray(comments)) {
        for (let i = comments.length - 1; i >= 0; i--) {
          const cm = String(comments[i]?.body || "").match(/\b(HM-\d{4,10})\b/i);
          if (cm && isValidCitizenId(cm[1])) {
            citizenId = cm[1].toUpperCase();
            if (!githubLogin) githubLogin = comments[i]?.user?.login || "";
            break;
          }
        }
      }
    } catch (err) {
      console.warn(`[task-hub] issue comments Citizen-ID lookup failed for ${repoName}#${issue.number}: ${err?.message || err}`);
    }
  }

  if (!citizenId) {
    try {
      const appFile = await getRepoFile(env, env.HUB_REPO, "ledger/applicants-log.json", env.HUB_BRANCH);
      const appLog = JSON.parse(appFile.text);
      const entries = [...(appLog.active_assignments || []), ...(appLog.applications || [])];
      const matchEntry = entries
        .reverse()
        .find((e) => String(e.task_uid || "").toUpperCase() === taskUid && isValidCitizenId(e.citizen_id));
      if (matchEntry) {
        citizenId = String(matchEntry.citizen_id).toUpperCase();
        if (!githubLogin && matchEntry.github) githubLogin = matchEntry.github;
      }
    } catch (err) {
      console.warn(`[task-hub] applicants-log Citizen-ID lookup failed for ${taskUid}: ${err?.message || err}`);
    }
  }

  if (!isValidCitizenId(citizenId)) {
    return jsonResp({ status: "ignored", reason: "verified_issue_missing_citizen_id", task_uid: taskUid });
  }
  if (!githubLogin) {
    githubLogin = issue.user?.login || payload.sender?.login || "contributor";
  }

  const [tasksFile, regFile] = await Promise.all([
    getRepoFile(env, env.HUB_REPO, "ledger/tasks-index.json", env.HUB_BRANCH),
    getRepoFile(env, env.HUB_REPO, "schema/repo-registry.json", env.HUB_BRANCH).catch(() => ({ text: '{"repositories":[]}' })),
  ]);
  const tasksIdx = JSON.parse(tasksFile.text);
  const repoRegistry = JSON.parse(regFile.text);

  const matched = (tasksIdx.tasks || []).find((t) => (t.task_uid || "").toUpperCase() === taskUid);
  const taskBaseScore = matched ? Number(matched.base_score) : Number(issueMeta.base_score || 250);
  const repoCanonicalBranch = resolveRepoScienceBranch(repoName, repoRegistry, null);
  const scienceBranch =
    (repoName !== env.HUB_REPO && repoCanonicalBranch) ||
    matched?.science_branch ||
    repoCanonicalBranch ||
    "governance-task-ledger";

  const { repoCount, multiRepoGamma, baseScore } = computeMultiRepoBaseScore({
    taskBaseScore,
    matchedTask: matched || issueMeta,
  });

  let kpiSla = 95;
  const closedAt = issue.closed_at || new Date().toISOString();
  if (matched?.sla_due && !Number.isNaN(Date.parse(matched.sla_due))) {
    const dueMs = Date.parse(matched.sla_due);
    const closedMs = Date.parse(closedAt);
    const lateDays = Math.ceil((closedMs - dueMs) / 86400000);
    kpiSla = lateDays <= 0 ? 100 : Math.max(50, 100 - lateDays * 10);
  }

  const weighted100 = 100 * 0.25 + 85 * 0.25 + 90 * 0.20 + kpiSla * 0.15 + 85 * 0.15;
  const qExec = Math.round((0.70 + (weighted100 / 100) * 0.55) * 100) / 100;
  const finalScore = Math.round(baseScore * qExec * 10) / 10;

  const ledgerRecord = {
    task_uid: taskUid,
    target_repo: repoName,
    science_branch: scienceBranch,
    citizen_id: citizenId,
    github: githubLogin,
    pr_url: issue.html_url,
    issue_url: issue.html_url,
    merged_at: closedAt,
    base_score: baseScore,
    gamma_multiplier: multiRepoGamma,
    q_exec: qExec,
    final_score: finalScore,
    reliability_100: Math.round(weighted100 * 10) / 10,
    review_rounds: 0,
    evaluation_path: "",
  };

  let finalCompData = null;
  for (let attempt = 1; attempt <= 4; attempt++) {
    const compFile = await getRepoFile(env, env.HUB_REPO, "ledger/verified-completions.json", env.HUB_BRANCH);
    const compData = JSON.parse(compFile.text);
    compData.completions = compData.completions || [];

    // Deduplicate strictly against merged PRs or prior issue completions for the same (task_uid, target_repo)
    const alreadyCredited = compData.completions.some(
      (c) =>
        (String(c.task_uid || "").toUpperCase() === taskUid &&
          String(c.target_repo || "").toLowerCase() === repoName.toLowerCase()) ||
        c.pr_url === issue.html_url ||
        c.issue_url === issue.html_url
    );
    if (alreadyCredited) {
      return jsonResp({
        status: "duplicate_ignored",
        reason: "already_credited_via_pr_or_issue",
        task_uid: taskUid,
        issue_url: issue.html_url,
      });
    }

    const existingSameTask = compData.completions.filter(
      (c) =>
        String(c.task_uid || "").toUpperCase() === taskUid &&
        String(c.citizen_id || "").toUpperCase() === citizenId
    );
    const capped = computeOptionACappedMultiRepoXp({
      baseScore: taskBaseScore,
      existingCompletions: existingSameTask,
      newQExec: qExec,
      gammaSla: 1.0,
    });
    ledgerRecord.raw_base_score = taskBaseScore;
    ledgerRecord.multi_repo_count = capped.deliveredCount;
    ledgerRecord.multi_repo_multiplier = capped.multiRepoMultiplier;
    ledgerRecord.task_total_xp = capped.totalTaskXp;
    ledgerRecord.final_score = capped.incrementalXp;
    ledgerRecord.gamma_multiplier = capped.multiRepoMultiplier;

    compData.completions.push(ledgerRecord);
    compData.updated_at = new Date().toISOString();

    try {
      await putRepoFile(
        env,
        env.HUB_REPO,
        "ledger/verified-completions.json",
        JSON.stringify(compData, null, 2) + "\n",
        `chore(ledger): verified issue completion ${taskUid} for ${citizenId} (+${ledgerRecord.final_score} XP)`,
        env.HUB_BRANCH,
        compFile.sha
      );
      finalCompData = compData;
      break;
    } catch (err) {
      if (attempt === 4 || !String(err.message || "").includes("409")) throw err;
    }
  }

  let contributorsXpDoc = null;
  try {
    const xpDocFile = await getRepoFile(env, env.HUB_REPO, "ledger/contributors-xp.json", env.HUB_BRANCH);
    if (xpDocFile?.text) contributorsXpDoc = JSON.parse(xpDocFile.text);
  } catch {}

  const xpPayload = buildXpAwardPayload({
    repoSlug: repoName,
    taskUid,
    activityTitle: issue.title || taskUid,
    xpAwarded: finalScore,
    baseScore,
    qExec,
    gammaMultiplier: multiRepoGamma,
    reviewQualityNote: `تحویل تأییدشده ایشو · اعتبار ${ledgerRecord.reliability_100}/100${repoCount > 1 ? ` · ${repoCount} مخزن` : ""}`,
    githubLogin,
    citizenId,
    scienceBranch,
    prOrIssueUrl: issue.html_url,
    eventKind: "issue",
    eventNumber: issue.number,
    eventSource: "issues.closed",
    completions: finalCompData?.completions || [ledgerRecord],
    contributorsXpDoc,
    orgName: env.GITHUB_ORG || "WORLD-OF-METARANG",
    hubRepo: env.HUB_REPO || "task-hub",
  });

  const dispatchResult = await dispatchXpAwardNotification(env, xpPayload);

  const repoEntry = (repoRegistry?.repositories || []).find(
    (r) => String(r.name || r.repo_slug || "").toLowerCase() === String(repoName || "").toLowerCase()
  ) || null;
  const discussionSync = await syncCompletedTaskToDiscussionsQueue(env, MEDIA_HELPERS, {
    taskUid,
    repoSlug: repoName,
    activityTitle: issue.title || taskUid,
    githubLogin,
    citizenId,
    baseScore,
    qExec,
    finalXp: finalScore,
    mergedAt: closedAt,
    prUrl: issue.html_url,
    issueBody: body,
    repoEntry,
    scienceBranch,
    tier: matched?.tier || issueMeta?.tier || "L4-architect",
    epicUid: matched?.epic_uid || issueMeta?.epic_uid || "EP-INFRA-00",
  }).catch((err) => ({ ok: false, error: err?.message || String(err) }));

  return jsonResp({
    status: "issue_completion_recorded",
    task_uid: taskUid,
    total_final_score: finalScore,
    xp_payload: xpPayload,
    xp_notification: dispatchResult,
    discussion_sync: discussionSync,
  });
}

async function handleGithubWebhook(request, env, ctx) {
  const event = request.headers.get("X-GitHub-Event") || "";
  const deliveryId = request.headers.get("X-GitHub-Delivery") || "";

  // Wave 1 Early X-GitHub-Event Allowlist Fast-Exit (202 Accepted, 0 KV/API calls before body parse)
  if (shouldFastPruneTaskHubEvent(event)) {
    const isolateStateEarly = getTaskHubIsolateState();
    const ringKey = deliveryId || `${event}:${Date.now()}`;
    const alreadySeen = recordRingBuffer(isolateStateEarly.webhookRing, ringKey);
    return jsonResp(
      {
        ignored: true,
        reason: "event_pruned",
        status: "ignored_zero_kv",
        event,
        deduplicated: alreadySeen,
        kv_writes: 0,
        kv_lists: 0,
      },
      202
    );
  }

  const raw = await request.text();
  if (!(await verifyGithubSignature(request, env, raw))) {
    return jsonResp({ error: "Invalid webhook signature" }, 401);
  }

  const payload = JSON.parse(raw);

  // Zero-KV / Zero-API Shield: short-circuit routine non-merging webhooks in isolate memory
  const isolateState = getTaskHubIsolateState();
  if (isRoutineIgnoredWebhook(event, payload)) {
    const ringKey = deliveryId || `${event}:${payload.action || ""}:${payload.repository?.name || ""}:${Date.now()}`;
    const alreadySeen = recordRingBuffer(isolateState.webhookRing, ringKey);
    return jsonResp(
      {
        ignored: true,
        reason: "routine_action_pruned",
        status: "ignored_zero_kv",
        event,
        action: payload.action || null,
        deduplicated: alreadySeen,
        kv_writes: 0,
        kv_lists: 0,
      },
      202
    );
  }
  if (deliveryId && recordRingBuffer(isolateState.webhookRing, `deliv:${deliveryId}`)) {
    return jsonResp({ status: "duplicate_delivery_ignored", delivery_id: deliveryId, kv_writes: 0, kv_lists: 0 });
  }

  // A. Zero-Touch Repo Provisioner on created or transferred
  if (event === "repository" && (payload.action === "created" || payload.action === "transferred")) {
    const res = await provisionNewOrTransferredRepo(env, payload.repository);
    return jsonResp({ status: "provisioned", ...res });
  }

  // A2. Dual-Channel Task Indexing & Base Score Calculation (Google Sheets + Direct GitHub Issues)
  if (
    event === "issues" &&
    ["opened", "edited", "labeled"].includes(payload.action) &&
    payload.repository?.name === env.HUB_REPO
  ) {
    if (["opened", "edited"].includes(payload.action) && isAccountabilityAppealIssue(payload.issue)) {
      const appealRes = await handleAccountabilityAppealEvent(event, payload, env, MEDIA_HELPERS);
      return jsonResp(appealRes);
    }
    const syncRes = await handleHubIssueSync(env, payload.issue, payload.action, payload.sender);
    const projectRes = await handleProjectWebhookEvent(event, payload, env, MEDIA_HELPERS).catch(() => null);
    const mediaRes = await handleMediaWebhookEvent(event, payload, env, MEDIA_HELPERS).catch(() => null);
    return jsonResp({ ...syncRes, project_sync: projectRes, media_sync: mediaRes });
  }

  // A3. AUTON-06 Infra-Cutover-Lock Guard + Verified Task Completion via issues.closed
  if (event === "issues" && payload.action === "closed") {
    const closedIssue = payload.issue || null;
    const closedRepo = payload.repository?.name || env.HUB_REPO;
    if (closedIssue && isInfraLockedIssue(closedIssue)) {
      let issueComments = [];
      try {
        const cData = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${closedRepo}/issues/${closedIssue.number}/comments?per_page=100`);
        if (Array.isArray(cData)) issueComments = cData;
      } catch (_) {
        issueComments = [];
      }
      const lockRes = await enforceInfraCutoverLockOnClose({
        org: env.GITHUB_ORG,
        repo: closedRepo,
        issue: closedIssue,
        comments: issueComments,
        ghFetch: (path, init) => ghFetch(env, path, init),
        notifyBale: async ({ repo: rName, text }) => {
          if (env.BALE_ROUTER && typeof env.BALE_ROUTER.notifyRepo === "function") {
            await env.BALE_ROUTER.notifyRepo({ repo: rName, text });
          }
        },
      });
      if (lockRes.reopened) {
        return jsonResp({ ok: true, action: "infra_lock_reopened", repo: closedRepo, issue: closedIssue.number, lock: lockRes });
      }
    }
    const issueXpResp = await handleVerifiedIssueClosedXp(env, payload);
    if (issueXpResp) return issueXpResp;
  }

  // B. Track /appeal, /apply and /assign commands
  if (event === "issue_comment" && payload.action === "created") {
    const comment = (payload.comment?.body || "").trim();
    if (isAppealSlashCommand(comment)) {
      const appealRes = await handleAccountabilityAppealEvent(event, payload, env, MEDIA_HELPERS);
      return jsonResp(appealRes);
    }
    const repoName = payload.repository?.name;
    const issueTitle = payload.issue?.title || "";
    const uidMatch = issueTitle.match(/\[([A-Z0-9-]+)\]/);
    const taskUid = uidMatch ? uidMatch[1] : `ISSUE-${payload.issue?.number}`;

    const applyMatch = comment.match(/^\/apply\s+@?([A-Za-z0-9-]+)\s+(HM-\d+)/i);
    const assignMatch = comment.match(/^\/assign\s+@?([A-Za-z0-9-]+)(?:\s+(HM-\d+))?/i);

    if (applyMatch || assignMatch) {
      await updateJsonRepoFileWithRetry(env, { getRepoFile, putRepoFile }, {
        repo: env.HUB_REPO,
        path: "ledger/applicants-log.json",
        branch: env.HUB_BRANCH,
        commitMessage: `chore(roster): update ${taskUid} via webhook`,
        mutate(log) {
          log.updated_at = new Date().toISOString();
          log.applications = Array.isArray(log.applications) ? log.applications : [];
          log.active_assignments = Array.isArray(log.active_assignments) ? log.active_assignments : [];
          if (applyMatch) {
            log.applications.push({
              task_uid: taskUid,
              target_repo: repoName,
              github: applyMatch[1],
              citizen_id: applyMatch[2].toUpperCase(),
              applied_at: new Date().toISOString(),
            });
          } else if (assignMatch) {
            log.active_assignments.push({
              task_uid: taskUid,
              target_repo: repoName,
              github: assignMatch[1],
              citizen_id: (assignMatch[2] || "HM-PENDING").toUpperCase(),
              issue_number: payload.issue?.number,
              assigned_at: new Date().toISOString().slice(0, 10),
              sla_due: new Date(Date.now() + 7 * 86400000).toISOString(),
            });
          }
          return { doc: log };
        },
      });
      return jsonResp({ status: "roster_updated", task_uid: taskUid });
    }
    if (payload.issue?.pull_request) {
      const botResp = await dispatchBot1001PrResponder(env, payload, event, { ghFetch });
      return jsonResp({ status: botResp.dispatched ? "bot1001_responder_dispatched" : "ignored", ...botResp });
    }
  }

  // B2. Option B PR inline review comment auto-responder
  if (event === "pull_request_review_comment" && payload.action === "created") {
    const botResp = await dispatchBot1001PrResponder(env, payload, event, { ghFetch });
    return jsonResp({ status: botResp.dispatched ? "bot1001_responder_dispatched" : "ignored", ...botResp });
  }

  // C. Merged Pull Request -> Real 5-KPI Calculation + AI Evaluation Archival + Resume Ledger
  if (event === "workflow_run" && payload.action === "completed" && payload.workflow_run?.conclusion === "success") {
    let wfPrs = Array.isArray(payload.workflow_run?.pull_requests) ? payload.workflow_run.pull_requests : [];
    const repoSlug = payload.repository?.name || "";
    const headSha = payload.workflow_run?.head_sha || "";
    const orgSlug = env.GITHUB_ORG || "WORLD-OF-METARANG";
    if (
      wfPrs.length === 0 &&
      repoSlug &&
      payload.workflow_run?.head_branch &&
      (isVerifiedBot1001User(payload.sender) || isVerifiedBot1001User(payload.workflow_run?.actor))
    ) {
      try {
        const openPrs = await ghFetch(
          env,
          `/repos/${orgSlug}/${repoSlug}/pulls?state=open&head=${encodeURIComponent(`${orgSlug}:${payload.workflow_run.head_branch}`)}`
        );
        if (Array.isArray(openPrs)) wfPrs = openPrs.filter((p) => !headSha || p?.head?.sha === headSha);
      } catch (_) {
        wfPrs = [];
      }
    }
    for (const pItem of wfPrs) {
      if (pItem?.number && repoSlug && env.WORKER_API_KEY) {
        const approveKey = `${repoSlug}#${pItem.number}:${headSha}:${payload.workflow_run?.id || ""}`;
        if (recordRingBuffer(isolateState.autoApproveRing, approveKey, 10 * 60 * 1000)) {
          continue;
        }
        const postCiTask = (async () => {
          try {
            const fullPr = await ghFetch(env, `/repos/${orgSlug}/${repoSlug}/pulls/${pItem.number}`);
            const hasArbVetoLabel = Array.isArray(fullPr?.labels) && fullPr.labels.some((l) => String(l?.name || "") === "arbitration:veto");
            if (fullPr?.state === "open" && fullPr?.head?.sha === headSha && hasArbVetoLabel) {
              await runPullRequestArbitration(
                env,
                { action: "synchronize", repository: payload.repository, pull_request: fullPr },
                { ...MEDIA_HELPERS, notifyBale }
              );
            }
          } catch (reArbErr) {
            console.error(JSON.stringify({ level: "error", component: "post_ci_rearbitration", error: reArbErr?.message || String(reArbErr) }));
          }
          const synthReq = new Request("https://internal/api/auto-approve-pr", {
            method: "POST",
            headers: { "Content-Type": "application/json", Authorization: `Bearer ${env.WORKER_API_KEY}` },
            body: JSON.stringify({ repo: repoSlug, pr_number: pItem.number }),
          });
          await handleAutoApproveGreenPr(synthReq, env);
        })().catch((err) => {
          console.error(JSON.stringify({ level: "error", component: "auto_approve_pr", error: err?.message || String(err) }));
        });
        if (ctx && typeof ctx.waitUntil === "function") {
          ctx.waitUntil(postCiTask);
        } else {
          await postCiTask;
        }
      }
    }
    return jsonResp({ status: "workflow_run_processed", repo: repoSlug, prs_checked: wfPrs.length, kv_writes: 0, kv_lists: 0 });
  }

  // C0. Control-Plane 5-Vault Governance Arbitration Council & Auto-Metadata (opened, synchronize, reopened, edited body/base)
  const prActionLower = String(payload.action || "").toLowerCase();
  const isEditedBodyOrBase =
    prActionLower === "edited" &&
    (payload?.changes?.body !== undefined || payload?.changes?.base !== undefined);
  if (
    event === "pull_request" &&
    (["opened", "synchronize", "reopened"].includes(prActionLower) || isEditedBodyOrBase) &&
    payload.pull_request
  ) {
    const arbRes = await runPullRequestArbitration(env, payload, { ...MEDIA_HELPERS, notifyBale });
    return jsonResp({ status: "arbitration_evaluated", ...arbRes });
  }

  // C0a. GOV-DATA-14 (DATA-03) + Option B PR Review Auto-Responder
  if (event === "pull_request_review" && prActionLower === "submitted" && payload.pull_request && payload.review) {
    const revAuthor = String(payload.review.user?.login || "").trim().toLowerCase();
    const revIsBot = String(payload.review.user?.type || "").toLowerCase() === "bot";
    const revState = String(payload.review.state || "").trim().toLowerCase();
    const revBody = String(payload.review.body || "");
    const revCommit = String(payload.review.commit_id || "").trim();
    const prHead = String(payload.pull_request.head?.sha || "").trim();
    if (!revIsBot && revAuthor === "hosseinqadiri" && revState === "approved" && revCommit && revCommit === prHead && revBody.includes("[ARCHITECT-DATA-APPROVED: HM-2000001]")) {
      const arbRes = await runPullRequestArbitration(env, {
        action: "synchronize",
        repository: payload.repository,
        pull_request: payload.pull_request,
      }, { ...MEDIA_HELPERS, notifyBale });
      const repoName = payload.repository?.name;
      const headSha = payload.pull_request?.head?.sha;
      if (repoName && headSha) {
        try {
          const runsResp = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/actions/runs?head_sha=${encodeURIComponent(headSha)}&per_page=20`);
          for (const run of runsResp?.workflow_runs || []) {
            if (run.conclusion === "failure") {
              await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/actions/runs/${run.id}/rerun-failed-jobs`, { method: "POST" }).catch(() => {});
            }
          }
        } catch {}
      }
      return jsonResp({ status: "architect_data_review_evaluated", ...arbRes });
    }
    const botResp = await dispatchBot1001PrResponder(env, payload, event, { ghFetch });
    return jsonResp({ status: botResp.dispatched ? "bot1001_responder_dispatched" : "ignored", ...botResp });
  }

  // C0b. Post-Close / Post-Merge Automatic TH-04 Queue Unblock & Branch Update
  if (event === "pull_request" && payload.action === "closed" && payload.pull_request && !payload.pull_request.merged) {
    const unblockRes = await handlePullRequestClosedUnblockQueue(env, payload, { ...MEDIA_HELPERS, notifyBale });
    return jsonResp({ status: "th04_unblock_evaluated", ...unblockRes });
  }

  if (event === "pull_request" && payload.action === "closed" && payload.pull_request?.merged) {
    const unblockTask = handlePullRequestClosedUnblockQueue(env, payload, { ...MEDIA_HELPERS, notifyBale }).catch((err) => {
      console.error(JSON.stringify({ level: "error", component: "th04_post_merge_unblock", error: err?.message || String(err) }));
    });
    if (ctx && typeof ctx.waitUntil === "function") {
      ctx.waitUntil(unblockTask);
    }
    const pr = payload.pull_request;
    const repoName = payload.repository.name;
    const body = pr.body || "";

    // Post-Merge Algorithm Drift & Living Constitution Digest Dispatch (GOV-ALGO-10, 0 KV writes)
    const orgSlug = env.GITHUB_ORG || "WORLD-OF-METARANG";
    const postMergeSyncTask = (async () => {
      try {
        const mergedFiles = await ghFetch(env, `/repos/${orgSlug}/${repoName}/pulls/${pr.number}/files?per_page=100`);
        if (Array.isArray(mergedFiles) && mergedFiles.length > 0) {
          await dispatchPostMergeAlgorithmSync(env, MEDIA_HELPERS, {
            org: orgSlug,
            repoName,
            prNumber: pr.number,
            mergeSha: pr.merge_commit_sha || pr.head?.sha || "main",
            changedFiles: mergedFiles,
          });
          await dispatchConstitutionRefreshIfNeeded(env, MEDIA_HELPERS, {
            org: orgSlug,
            repoName,
            changedFiles: mergedFiles,
          });
        }
      } catch (err) {
        console.error(JSON.stringify({ level: "error", component: "post_merge_algo_sync", error: err?.message || String(err) }));
      }
    })();
    if (ctx && typeof ctx.waitUntil === "function") {
      ctx.waitUntil(postMergeSyncTask);
    }

    // Auto-sync centralized PR templates & metarang-core.yml caller when ci-actions PR merges
    let ciSyncResults = null;
    if (repoName === "ci-actions") {
      try {
        const changedFiles = await ghFetch(env, `/repos/${env.GITHUB_ORG}/ci-actions/pulls/${pr.number}/files?per_page=100`);
        if (Array.isArray(changedFiles)) {
          const names = changedFiles.map((f) => f.filename || "");
          ciSyncResults = {};
          if (names.some((n) => n.startsWith("templates/pr/"))) {
            ciSyncResults.pr_templates = await syncPrTemplatesFromCiActions(env);
          }
          if (!Object.keys(ciSyncResults).length) ciSyncResults = null;
        }
      } catch (e) {
        console.error("ci-actions auto-sync error:", e?.message || e);
      }
    }

    // Process 1 or multiple Hub-tracked sub-issues delivered in a single PR
    const uidLineMatch = body.match(/\*?\*?Task-UIDs?:?\*?\*?:?\s*([^\n\r]+)/i);
    let taskUids = uidLineMatch
      ? [...new Set((uidLineMatch[1].match(/\b(?:EP|MR)-[A-Z0-9-]+\b/gi) || []).map((u) => u.toUpperCase()))]
      : [];
    const cidMatch = body.match(/\*?\*?Citizen-ID:?\*?\*?:?\s*`?(HM-\d{4,10})`?/i);
    let citizenId = cidMatch ? cidMatch[1].toUpperCase() : "";

    const mergedBaseRefEarly = String(pr.base?.ref || "").trim();
    const mergedHeadRefEarly = String(pr.head?.ref || "").trim();
    const mergedLabelsEarly = (pr.labels || []).map((l) => (typeof l === "string" ? l : l?.name)).filter(Boolean);
    const isMainPromotionCandidate = isOfficialStagePromotionPr({
      baseRef: mergedBaseRefEarly,
      headRef: mergedHeadRefEarly,
      labels: mergedLabelsEarly,
      stageBranch: "staging",
    });

    // GAP-GOV-011: When an official promotion PR (`staging -> main` or `promote/<TASK-UID> -> main`)
    // merges into `main`, automatically discover promoted Task-UIDs from branch/commits/open `stage:staging-qa` issues.
    const promotedQaIssues = [];
    if (isMainPromotionCandidate) {
      const uidSet = new Set(taskUids);
      const extractUidsFromText = (txt) => {
        for (const m of String(txt || "").match(/\b(?:EP|MR)-[A-Z0-9-]+\b/gi) || []) {
          uidSet.add(m.toUpperCase());
        }
      };
      extractUidsFromText(pr.title || "");
      extractUidsFromText(mergedHeadRefEarly);
      extractUidsFromText(body);

      try {
        const commitsResp = await ghFetch(env, `/repos/${orgSlug}/${repoName}/pulls/${pr.number}/commits?per_page=100`);
        if (Array.isArray(commitsResp)) {
          for (const c of commitsResp) {
            extractUidsFromText(c?.commit?.message || "");
          }
        }
      } catch (commitErr) {
        console.warn(`Stage-11 promotion commits lookup warning for ${repoName}#${pr.number}:`, commitErr?.message || commitErr);
      }

      const seenIssueKey = new Set();
      const addQaIssue = (repoSlugItem, issueObj) => {
        const num = Number(issueObj?.number || 0);
        if (!num || issueObj?.pull_request) return;
        const key = `${repoSlugItem.toLowerCase()}#${num}`;
        if (seenIssueKey.has(key)) return;
        seenIssueKey.add(key);
        const issueUids = [...new Set(`${issueObj.title || ""}\n${issueObj.body || ""}`.match(/\b(?:EP|MR)-[A-Z0-9-]+\b/gi) || [])].map((u) => u.toUpperCase());
        for (const u of issueUids) uidSet.add(u);
        if (!citizenId) {
          const issCid = String(issueObj.body || "").match(/\*?\*?Citizen-ID:?\*?\*?:?\s*`?(HM-\d{4,10})`?/i);
          if (issCid && issCid[1].toUpperCase() !== "HM-0000000") citizenId = issCid[1].toUpperCase();
        }
        promotedQaIssues.push({ repo: repoSlugItem, number: num, task_uids: issueUids });
      };

      const linkRe = /(?:Closes|Fixes|Resolves|Refs)\s+\[?(?:(?:WORLD-OF-METARANG\/)?([a-z0-9._-]+))?#(\d+)\]?/gi;
      let lm;
      while ((lm = linkRe.exec(body)) !== null) {
        const refRepo = (lm[1] || repoName).trim();
        const refNum = Number(lm[2]);
        if (refNum) {
          try {
            const iss = await ghFetch(env, `/repos/${orgSlug}/${refRepo}/issues/${refNum}`);
            if (iss && !iss.pull_request) addQaIssue(refRepo, iss);
          } catch (issErr) {
            console.warn(`Stage-11 linked issue lookup warning for ${refRepo}#${refNum}:`, issErr?.message || issErr);
          }
        }
      }

      for (const qPath of [
        { repo: repoName, path: `/repos/${orgSlug}/${repoName}/issues?state=open&labels=stage%3Astaging-qa&per_page=50` },
        { repo: env.HUB_REPO || "task-hub", path: `/repos/${orgSlug}/${env.HUB_REPO || "task-hub"}/issues?state=open&labels=stage%3Astaging-qa,target%3A${encodeURIComponent(repoName)}&per_page=50` },
      ]) {
        try {
          const qaList = await ghFetch(env, qPath.path);
          if (Array.isArray(qaList)) {
            for (const iss of qaList) {
              if (iss && !iss.pull_request) addQaIssue(qPath.repo, iss);
            }
          }
        } catch (qaErr) {
          console.warn(`Stage-11 staging-qa issue list warning for ${qPath.repo}:`, qaErr?.message || qaErr);
        }
      }

      taskUids = [...uidSet];
    }

    if (!taskUids.length || !citizenId || citizenId.toUpperCase() === "HM-0000000") {
      return jsonResp(ciSyncResults ? { status: "ci_synced", ...ciSyncResults } : { status: "ignored", reason: "not_hub_tracked_pr" });
    }

    // Citizen-ID ownership anti-spoof verification against schema/citizen-roster.json
    const prAuthorLogin = String(pr.user?.login || "").trim().toLowerCase();
    try {
      const rosterFile = await getRepoFile(env, env.HUB_REPO, "schema/citizen-roster.json", env.HUB_BRANCH).catch(() => null);
      if (rosterFile?.text && prAuthorLogin) {
        const rosterDoc = JSON.parse(rosterFile.text);
        const citizens = Array.isArray(rosterDoc?.citizens) ? rosterDoc.citizens : [];
        const byCid = citizens.find((c) => String(c.citizen_id || "").toUpperCase() === citizenId);
        const byLogin = citizens.find((c) => String(c.github_login || "").toLowerCase() === prAuthorLogin);
        if (byCid && byCid.anti_spoof_locked !== false && String(byCid.github_login || "").toLowerCase() !== prAuthorLogin) {
          return jsonResp({
            status: "rejected",
            reason: "ID_SPOOF_VETO",
            citizen_id: citizenId,
            claimed_by: prAuthorLogin,
            registered_owner: byCid.github_login,
          }, 403);
        }
        if (
          byLogin &&
          byLogin.citizen_id &&
          ["CLAIMED", "ROSTER_VERIFIED"].includes(String(byLogin.status || "").toUpperCase()) &&
          String(byLogin.citizen_id).toUpperCase() !== citizenId
        ) {
          return jsonResp({
            status: "rejected",
            reason: "ID_SPOOF_VETO",
            citizen_id: citizenId,
            claimed_by: prAuthorLogin,
            expected_citizen_id: byLogin.citizen_id,
          }, 403);
        }
      }
    } catch (rosterErr) {
      console.warn("citizen-roster.json anti-spoof check warning:", rosterErr?.message || rosterErr);
    }

    // Fetch PR reviews to count CHANGES_REQUESTED rounds
    const reviews = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/pulls/${pr.number}/reviews`);
    const changeRounds = reviews.filter((r) => r.state === "CHANGES_REQUESTED").length;

    // Inspect PR changed files & check runs for deterministic Self-Remediation regression-test + CI verification
    let prChangedFiles = [];
    try {
      const filesResp = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/pulls/${pr.number}/files?per_page=100`);
      if (Array.isArray(filesResp)) prChangedFiles = filesResp;
    } catch (filesErr) {
      console.warn(`PR files lookup warning for ${repoName}#${pr.number}:`, filesErr?.message || filesErr);
    }
    const hasRegressionTest = hasRegressionTestFile(prChangedFiles);

    let ciPassed = true;
    if (pr.head?.sha) {
      try {
        const checksResp = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/commits/${pr.head.sha}/check-runs?per_page=100`);
        if (Array.isArray(checksResp?.check_runs)) {
          ciPassed = didCiCheckRunsPass(checksResp.check_runs);
        }
      } catch (chkErr) {
        console.warn(`PR check-runs lookup warning for ${repoName}@${pr.head.sha}:`, chkErr?.message || chkErr);
      }
    }

    // Fetch PR comments to extract verified bot-authored Gemini AI Spec Gate evaluation JSON & summary
    const TRUSTED_AI_REVIEW_BOTS = new Set([
      "github-actions[bot]",
      "world-of-metarang-governance-app[bot]",
    ]);
    const comments = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repoName}/issues/${pr.number}/comments`);
    const aiComments = (Array.isArray(comments) ? comments : []).filter((c) => {
      const login = String(c?.user?.login || "").toLowerCase();
      return (
        c?.user?.type === "Bot" &&
        TRUSTED_AI_REVIEW_BOTS.has(login) &&
        (c.body || "").includes("<!-- METARANG-AI-REVIEW")
      );
    });
    const latestAiComment = aiComments.length ? aiComments[aiComments.length - 1].body : "";
    let aiMeta = { quality_score_0_100: 85, kpi_docs_0_100: 85, passed: true, override: false };
    const aiJsonMatch = latestAiComment.match(/<!--\s*METARANG-AI-REVIEW\s*(\{.*?\})\s*-->/);
    if (aiJsonMatch) {
      try {
        aiMeta = { ...aiMeta, ...JSON.parse(aiJsonMatch[1]) };
      } catch (aiParseErr) {
        console.warn("Invalid METARANG-AI-REVIEW JSON:", aiParseErr?.message || aiParseErr);
      }
    }

    const [tasksFile, regFile, xpDocFile] = await Promise.all([
      getRepoFile(env, env.HUB_REPO, "ledger/tasks-index.json", env.HUB_BRANCH),
      getRepoFile(env, env.HUB_REPO, "schema/repo-registry.json", env.HUB_BRANCH).catch(() => ({ text: '{"repositories":[]}' })),
      getRepoFile(env, env.HUB_REPO, "ledger/contributors-xp.json", env.HUB_BRANCH).catch(() => null),
    ]);
    const tasksIdx = JSON.parse(tasksFile.text);
    const repoRegistry = JSON.parse(regFile.text);
    let contributorsXpDoc = null;
    try {
      if (xpDocFile?.text) contributorsXpDoc = JSON.parse(xpDocFile.text);
    } catch (xpParseErr) {
      console.warn("Invalid contributors-xp.json:", xpParseErr?.message || xpParseErr);
    }

    // GOV-STAGE-11: Merges into `stage_branch` on `dokploy_stage_enabled: true` repos
    // keep linked bug issues OPEN with `stage:staging-qa`, post bilingual Dokploy + k6 QA checklist,
    // and defer XP settlement until stage-verified `main` promotion.
    const mergedRepoEntry = (repoRegistry?.repositories || []).find(
      (r) => String(r.name || r.repo_slug || "").toLowerCase() === String(repoName || "").toLowerCase()
    ) || null;
    const repoStageBranch = String(mergedRepoEntry?.stage_branch || "staging").trim();
    const mergedBaseRef = String(pr.base?.ref || "").trim();
    const isStage11MainPromotion =
      mergedRepoEntry?.dokploy_stage_enabled === true &&
      isOfficialStagePromotionPr({
        baseRef: mergedBaseRef,
        headRef: mergedHeadRefEarly,
        labels: mergedLabelsEarly,
        stageBranch: repoStageBranch,
      });
    if (
      mergedRepoEntry?.dokploy_stage_enabled === true &&
      repoStageBranch &&
      mergedBaseRef.toLowerCase() === repoStageBranch.toLowerCase()
    ) {
      const stageQaLabel = "stage:staging-qa";
      const linkedIssues = [];
      const linkRe = /(?:Closes|Fixes|Resolves|Refs)\s+\[?(?:(?:WORLD-OF-METARANG\/)?([a-z0-9._-]+))?#(\d+)\]?/gi;
      let lm;
      while ((lm = linkRe.exec(body)) !== null) {
        const refRepo = (lm[1] || repoName).trim();
        const refNum = Number(lm[2]);
        if (refNum && !linkedIssues.some((x) => x.repo.toLowerCase() === refRepo.toLowerCase() && x.number === refNum)) {
          linkedIssues.push({ repo: refRepo, number: refNum });
        }
      }

      try {
        await ghFetch(env, `/repos/${orgSlug}/${repoName}/labels`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            name: stageQaLabel,
            color: "F59E0B",
            description: "ادغام‌شده در شاخه staging و در انتظار تست Dokploy و k6",
          }),
        });
      } catch {}
      await ghFetch(env, `/repos/${orgSlug}/${repoName}/issues/${pr.number}/labels`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ labels: [stageQaLabel] }),
      }).catch(() => {});

      const labeledIssues = [];
      for (const li of linkedIssues) {
        try {
          await ghFetch(env, `/repos/${orgSlug}/${li.repo}/labels`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              name: stageQaLabel,
              color: "F59E0B",
              description: "ادغام‌شده در شاخه staging و در انتظار تست Dokploy و k6",
            }),
          }).catch(() => {});
          await ghFetch(env, `/repos/${orgSlug}/${li.repo}/issues/${li.number}/labels`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ labels: [stageQaLabel] }),
          });
          // Keep linked bug/sub-issues OPEN until main promotion
          const issueObj = await ghFetch(env, `/repos/${orgSlug}/${li.repo}/issues/${li.number}`).catch(() => null);
          if (issueObj && issueObj.state === "closed" && !issueObj.pull_request) {
            await ghFetch(env, `/repos/${orgSlug}/${li.repo}/issues/${li.number}`, {
              method: "PATCH",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ state: "open" }),
            }).catch(() => {});
          }
          labeledIssues.push(`${li.repo}#${li.number}`);
        } catch {}
      }

      const stageSha = String(pr.merge_commit_sha || pr.head?.sha || "").slice(0, 12);
      const qaChecklist = [
        `### 🧪 ادغام در شاخه \`${repoStageBranch}\` انجام شد — چک‌لیست QA دکپلوی و \`k6\` (\`GOV-STAGE-11\`)`,
        "",
        `- **وضعیت XP:** تسویه امتیاز XP و بستن نهایی ایشو تا ادغام PR ارتقای تأییدشده به \`main\` به تعویق افتاد.`,
        `- **برچسب مرحله:** \`stage:staging-qa\` روی PR و ایشوهای مرتبط (${labeledIssues.join(", ") || "N/A"}) اعمال شد.`,
        `- **Staging SHA:** \`${stageSha || "N/A"}\` · **Task-UID:** \`${taskUids.join(", ")}\``,
        "",
        "#### ✅ Dokploy Stage + Grafana `k6` Promotion Checklist (`AUD-05`)",
        `- [ ] Confirm Dokploy \`${repoStageBranch}\` deployment is healthy with \`0\` container crashloops.`,
        `- [ ] Run \`WORLD-OF-METARANG/audit-engine/.github/workflows/stage-k6-auth-audit.yml\` against staging (\`staging_sha=${stageSha}\`).`,
        `- [ ] Open official promotion PR (\`${repoStageBranch} -> main\` or \`promote/${taskUids[0] || "TASK"} -> main\`) carrying \`<!-- METARANG-STAGE-K6-EVIDENCE {...} -->\` (\`thresholds_passed: true\`, \`unexpected_403: 0\`, \`unexpected_5xx: 0\`).`,
      ].join("\n");

      await ghFetch(env, `/repos/${orgSlug}/${repoName}/issues/${pr.number}/comments`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ body: qaChecklist }),
      }).catch(() => {});

      return jsonResp({
        status: "staging_qa_deferred",
        repo: repoName,
        base_branch: mergedBaseRef,
        stage_branch: repoStageBranch,
        xp_deferred: true,
        task_uids: taskUids,
        labeled_issues: labeledIssues,
      });
    }

    const kpiSecurity = 100;
    const kpiTestsQuality = Number(aiMeta.quality_score_0_100 || 85);
    const kpiReview = Math.max(50, 100 - changeRounds * 12);
    const kpiDocs = Number(aiMeta.kpi_docs_0_100 || 85);

    const recordedItems = [];

    for (const taskUid of taskUids) {
      const matched = (tasksIdx.tasks || []).find((t) => (t.task_uid || "").toUpperCase() === taskUid);
      const taskBaseScore = matched ? Number(matched.base_score) : 250;
      const repoCanonicalBranch = resolveRepoScienceBranch(repoName, repoRegistry, null);
      const scienceBranch =
        (repoName !== env.HUB_REPO && repoCanonicalBranch) ||
        matched?.science_branch ||
        repoCanonicalBranch ||
        "governance-task-ledger";

      // Effort-Preserving Multi-Repo Equity Formula (SEC-TH-04: excludes all-39-repos & all-40-repos)
      const { repoCount, multiRepoGamma, baseScore } = computeMultiRepoBaseScore({
        taskBaseScore,
        matchedTask: matched,
      });
      const evalFileSlug = repoCount > 1 ? `${taskUid}__${repoName}` : taskUid;

      let kpiSla = 95;
      if (matched?.sla_due && !Number.isNaN(Date.parse(matched.sla_due))) {
        const dueMs = Date.parse(matched.sla_due);
        const mergedMs = Date.parse(pr.merged_at || new Date().toISOString());
        const lateDays = Math.ceil((mergedMs - dueMs) / 86400000);
        kpiSla = lateDays <= 0 ? 100 : Math.max(50, 100 - lateDays * 10);
      }

      const weighted100 =
        kpiSecurity * 0.25 + kpiTestsQuality * 0.25 + kpiReview * 0.20 + kpiSla * 0.15 + kpiDocs * 0.15;
      const qExec = Math.round((0.70 + (weighted100 / 100) * 0.55) * 100) / 100;
      const finalScore = Math.round(baseScore * qExec * 10) / 10;
      const evalPath = `contributors/evaluations/${citizenId}/${evalFileSlug}.md`;

      const evalDoc = [
        `# کارنامه ارزیابی تخصصی — ${citizenId} | ${taskUid}`,
        "",
        `- **مخزن:** \`${env.GITHUB_ORG}/${repoName}\``,
        `- **شاخه علمی:** \`${scienceBranch}\``,
        `- **مجری:** @${pr.user.login} (\`${citizenId}\`)`,
        `- **لینک PR ادغام‌شده:** ${pr.html_url}`,
        `- **تاریخ مرج:** ${pr.merged_at}`,
        "",
        "## تفکیک ۵ شاخص KPI و امتیاز نهایی",
        "| شاخص KPI | وزن | امتیاز (از ۱۰۰) |",
        "| :--- | :---: | :---: |",
        `| عبور از گیت امنیتی و استاندارد حاکمیتی | 25% | ${kpiSecurity} |`,
        `| پوشش تست و کیفیت مهندسی (Gemini AI) | 25% | ${kpiTestsQuality} |`,
        `| بهره‌وری بازبینی کد (${changeRounds} دور اصلاح) | 20% | ${kpiReview} |`,
        `| تحویل به‌موقع (SLA) | 15% | ${kpiSla} |`,
        `| مستندسازی و Conventional Commits | 15% | ${kpiDocs} |`,
        `| **امتیاز وزنی کل / ضریب Q_exec / امتیاز نهایی** | **100%** | **${weighted100.toFixed(1)} / ${qExec} / ${finalScore} XP** |`,
        "",
        "---",
        "",
        latestAiComment || "> گزارش تحلیلی Gemini AI ثبت نشده بود.",
      ].join("\n");

      recordedItems.push({
        task_uid: taskUid,
        target_repo: repoName,
        science_branch: scienceBranch,
        citizen_id: citizenId,
        github: pr.user.login,
        pr_url: pr.html_url,
        merged_at: pr.merged_at,
        base_score: baseScore,
        gamma_multiplier: multiRepoGamma,
        q_exec: qExec,
        final_score: finalScore,
        reliability_100: Math.round(weighted100 * 10) / 10,
        review_rounds: changeRounds,
        has_regression_test: hasRegressionTest,
        ci_passed: ciPassed,
        evaluation_path: evalPath,
        eval_doc: evalDoc,
        weighted100,
        repo_count: repoCount,
      });
    }

    // Atomic ledger update with optimistic 409 SHA-conflict retry
    let newlyAdded = [];
    let finalCompData = null;
    for (let attempt = 1; attempt <= 4; attempt++) {
      const compFile = await getRepoFile(env, env.HUB_REPO, "ledger/verified-completions.json", env.HUB_BRANCH);
      const compData = JSON.parse(compFile.text);
      compData.completions = compData.completions || [];

      newlyAdded = recordedItems.filter(
        (item) =>
          !compData.completions.some(
            (c) =>
              (c.pr_url === pr.html_url && c.task_uid === item.task_uid) ||
              (c.task_uid === item.task_uid &&
                c.target_repo === item.target_repo &&
                repoName === item.target_repo &&
                item.evaluation_path.includes("__"))
          )
      );
      if (!newlyAdded.length) {
        return jsonResp({ status: "duplicate_ignored", task_uids: taskUids, pr_url: pr.html_url });
      }

      const itemsToCommit = [];
      for (const item of newlyAdded) {
        const existingSameTask = compData.completions.filter(
          (c) =>
            String(c.task_uid || "").toUpperCase() === item.task_uid &&
            String(c.citizen_id || "").toUpperCase() === citizenId
        );
        const matchedForCap = (tasksIdx.tasks || []).find(
          (t) => (t.task_uid || "").toUpperCase() === item.task_uid
        );
        const canonicalTaskBase = Number(matchedForCap?.base_score || item.base_score || 250);
        const capped = computeOptionACappedMultiRepoXp({
          baseScore: canonicalTaskBase,
          existingCompletions: existingSameTask,
          newQExec: item.q_exec,
          gammaSla: 1.0,
        });
        const isMultiRepoTask =
          item.repo_count > 1 ||
          String(matchedForCap?.fanout_mode || "").toUpperCase() === "MULTI_REPO" ||
          existingSameTask.length > 0;
        const alreadyRecordedRepo = existingSameTask.some(
          (c) => String(c.target_repo || "").toLowerCase() === String(item.target_repo || "").toLowerCase()
        );
        if (isMultiRepoTask && alreadyRecordedRepo && capped.incrementalXp <= 0) {
          console.info(
            JSON.stringify({
              level: "info",
              component: "verified_completions_ledger",
              action: "skip_redundant_capped_zero_xp_commit",
              task_uid: item.task_uid,
              target_repo: item.target_repo,
              pr_url: pr.html_url,
              delivered_count: capped.deliveredCount,
            })
          );
          continue;
        }
        item.raw_base_score = canonicalTaskBase;
        item.multi_repo_count = capped.deliveredCount;
        item.multi_repo_multiplier = capped.multiRepoMultiplier;
        item.gamma_multiplier = capped.multiRepoMultiplier;
        item.task_total_xp = capped.totalTaskXp;
        item.final_score = capped.incrementalXp;

        let existingEvalSha = undefined;
        try {
          const existingEval = await getRepoFile(env, env.HUB_REPO, item.evaluation_path, env.HUB_BRANCH);
          existingEvalSha = existingEval.sha;
        } catch (evalErr) {
          if (!String(evalErr?.message || "").includes("404")) {
            console.warn(`Eval lookup warning for ${item.evaluation_path}: ${evalErr?.message || evalErr}`);
          }
        }
        await putRepoFile(
          env,
          env.HUB_REPO,
          item.evaluation_path,
          item.eval_doc,
          `docs(eval): record AI evaluation report for ${citizenId} on ${item.task_uid}`,
          env.HUB_BRANCH,
          existingEvalSha
        );
        const { eval_doc, weighted100, repo_count, ...ledgerRecord } = item;
        compData.completions.push(ledgerRecord);
        itemsToCommit.push(item);
      }

      if (!itemsToCommit.length) {
        return jsonResp({
          status: "capped_repo_already_recorded",
          reason: "multi_repo_cap_reached_and_repo_already_delivered",
          task_uids: taskUids,
          pr_url: pr.html_url,
        });
      }
      newlyAdded = itemsToCommit;

      compData.updated_at = new Date().toISOString();
      const totalAwardedXp = Math.round(newlyAdded.reduce((acc, x) => acc + x.final_score, 0) * 10) / 10;
      try {
        await putRepoFile(
          env,
          env.HUB_REPO,
          "ledger/verified-completions.json",
          JSON.stringify(compData, null, 2) + "\n",
          `chore(ledger): verified completion ${newlyAdded.map((x) => x.task_uid).join(", ")} for ${citizenId} (+${totalAwardedXp} XP)`,
          env.HUB_BRANCH,
          compFile.sha
        );
        finalCompData = compData;
        break;
      } catch (err) {
        if (attempt === 4 || !String(err.message || "").includes("409")) throw err;
      }
    }

    const totalXp = Math.round(newlyAdded.reduce((acc, x) => acc + x.final_score, 0) * 10) / 10;
    const xpNotifications = [];
    for (const item of newlyAdded) {
      const reviewNote = `${item.review_rounds} دور اصلاح · اعتبار ${item.reliability_100}/100${item.repo_count > 1 ? ` · ${item.repo_count} مخزن` : ""}`;
      const xpPayload = buildXpAwardPayload({
        repoSlug: repoName,
        taskUid: item.task_uid,
        activityTitle: pr.title || item.task_uid,
        xpAwarded: item.final_score,
        baseScore: item.base_score,
        qExec: item.q_exec,
        gammaMultiplier: item.gamma_multiplier || 1.0,
        reviewQualityNote: reviewNote,
        githubLogin: pr.user?.login || "contributor",
        citizenId,
        scienceBranch: item.science_branch,
        prOrIssueUrl: pr.html_url,
        eventKind: "pr",
        eventNumber: pr.number,
        eventSource: "pull_request.closed",
        completions: finalCompData?.completions || [],
        contributorsXpDoc,
        orgName: env.GITHUB_ORG || "WORLD-OF-METARANG",
        hubRepo: env.HUB_REPO || "task-hub",
      });
      const dispatchRes = await dispatchXpAwardNotification(env, xpPayload);
      xpNotifications.push({
        task_uid: item.task_uid,
        delivery_id: xpPayload.delivery_id,
        ...dispatchRes,
      });

      const matchedTask = (tasksIdx.tasks || []).find((t) => (t.task_uid || "").toUpperCase() === item.task_uid);
      const repoEntry = (repoRegistry?.repositories || []).find(
        (r) => String(r.name || r.repo_slug || "").toLowerCase() === String(repoName || "").toLowerCase()
      ) || null;
      await syncCompletedTaskToDiscussionsQueue(env, MEDIA_HELPERS, {
        taskUid: item.task_uid,
        repoSlug: repoName,
        prNumber: pr.number,
        activityTitle: pr.title || item.task_uid,
        githubLogin: pr.user?.login || "contributor",
        citizenId,
        baseScore: item.base_score,
        qExec: item.q_exec,
        finalXp: item.final_score,
        mergedAt: pr.merged_at,
        prUrl: pr.html_url,
        prBody: body,
        repoEntry,
        scienceBranch: item.science_branch,
        tier: matchedTask?.tier || "L4-architect",
        epicUid: matchedTask?.epic_uid || "EP-INFRA-00",
      }).catch(() => {});
    }
    invalidateQueueIdleCache();
    invalidateMediaDigestCache();

    // Auto-Claim Hook: migrate any unclaimed/<github_login>.md & historical/accountability records to Citizen-ID
    const autoClaim = await claimUnclaimedProfileOnMerge(env, pr.user?.login, citizenId).catch((err) => ({
      claimed: false,
      error: err?.message || String(err),
    }));

    // Automated 75% Self-Remediated Forgiveness & Peer-Remediation Hook (GOV-PROTO-2026-001)
    const accountabilityRemediation = await reconcileAccountabilityRemediationOnMerge(env, {
      taskUids: newlyAdded.map((x) => x.task_uid),
      targetRepo: repoName,
      prAuthorLogin: pr.user?.login,
      prUrl: pr.html_url,
      prNumber: pr.number,
      mergedAt: pr.merged_at,
      hasRegressionTest,
      ciPassed,
    }).catch((err) => ({
      updatedCount: 0,
      error: err?.message || String(err),
    }));

    // GAP-GOV-011: Complete Stage-11 main promotion lifecycle — remove `stage:staging-qa` label
    // and post bilingual M3 verification completion notice on promoted issues & PR.
    let stage11Promotion = null;
    if (isStage11MainPromotion) {
      const cleanedIssues = [];
      const mergeShaShort = String(pr.merge_commit_sha || pr.head?.sha || "").slice(0, 12);
      const promotedUidList = newlyAdded.map((x) => x.task_uid);
      const m3NoticeBody = [
        `### ✅ ارتقای مرحله M3 به \`main\` تکمیل شد | Stage-11 Production Promotion & M3 Verification Complete`,
        "",
        `- **فارسی:** ارتقای رسمی شاخه \`${mergedHeadRefEarly}\` به \`main\` در مخزن \`${orgSlug}/${repoName}\` (PR #${pr.number} · کامیت \`${mergeShaShort || "N/A"}\`) با موفقیت انجام شد. برچسب \`stage:staging-qa\` حذف گردید و تسویه امتیاز XP معوق برای \`${promotedUidList.join(", ")}\` ثبت شد (+${totalXp} XP).`,
        `- **English:** Official Stage-11 promotion (\`${mergedHeadRefEarly} -> main\`, PR #${pr.number}, commit \`${mergeShaShort || "N/A"}\`) completed on \`${orgSlug}/${repoName}\`. Removed \`stage:staging-qa\`, settled deferred XP once per promoted \`Task-UID\` (\`${promotedUidList.join(", ")}\`, +${totalXp} XP), and finalized M3 production verification.`,
        `<!-- METARANG-STAGE11-M3-COMPLETE {"repo":"${repoName}","pr":${pr.number},"sha":"${mergeShaShort}","task_uids":${JSON.stringify(promotedUidList)}} -->`,
      ].join("\n");

      await ghFetch(
        env,
        `/repos/${orgSlug}/${repoName}/issues/${pr.number}/labels/stage%3Astaging-qa`,
        { method: "DELETE" }
      ).catch(() => {});
      await ghFetch(env, `/repos/${orgSlug}/${repoName}/issues/${pr.number}/comments`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ body: m3NoticeBody }),
      }).catch((m3PrErr) => {
        console.warn(`Stage-11 M3 PR comment warning for ${repoName}#${pr.number}:`, m3PrErr?.message || m3PrErr);
      });

      for (const qaIss of promotedQaIssues) {
        await ghFetch(
          env,
          `/repos/${orgSlug}/${qaIss.repo}/issues/${qaIss.number}/labels/stage%3Astaging-qa`,
          { method: "DELETE" }
        ).catch(() => {});
        await ghFetch(env, `/repos/${orgSlug}/${qaIss.repo}/issues/${qaIss.number}/comments`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ body: m3NoticeBody }),
        }).catch((m3IssErr) => {
          console.warn(`Stage-11 M3 issue comment warning for ${qaIss.repo}#${qaIss.number}:`, m3IssErr?.message || m3IssErr);
        });
        cleanedIssues.push(`${qaIss.repo}#${qaIss.number}`);
      }

      stage11Promotion = {
        promoted_task_uids: promotedUidList,
        cleaned_stage_qa_issues: cleanedIssues,
        m3_notified: true,
      };
    }

    return jsonResp({
      status: "completion_recorded",
      task_uids: newlyAdded.map((x) => x.task_uid),
      total_final_score: totalXp,
      items: newlyAdded.map((x) => ({
        task_uid: x.task_uid,
        final_score: x.final_score,
        q_exec: x.q_exec,
        gamma_multiplier: x.gamma_multiplier,
      })),
      xp_notifications: xpNotifications,
      auto_claim: autoClaim,
      accountability_remediation: accountabilityRemediation,
      stage11_promotion: stage11Promotion,
    });
  }

  if (["discussion", "discussion_comment"].includes(String(event || "").toLowerCase())) {
    await handleDaoPromptWebhookOrVote(event, payload, env, ghFetch).catch(() => null);
  }
  const projectRes = await handleProjectWebhookEvent(event, payload, env, MEDIA_HELPERS);
  const mediaRes = MEDIA_RELEVANT_WEBHOOK_EVENTS.has(String(event || "").toLowerCase())
    ? await handleMediaWebhookEvent(event, payload, env, MEDIA_HELPERS)
    : null;
  if (projectRes?.synced_projects?.length) {
    return jsonResp({ status: "project_synced", ...projectRes, media: mediaRes || null });
  }
  if (mediaRes?.activityType) {
    return jsonResp({ status: "media_activity_recorded", ...mediaRes });
  }
  return jsonResp({ status: "ignored", event, action: payload.action });
}


const MEDIA_HELPERS = {
  ghFetch,
  ghGraphQL,
  getRepoFile,
  getRepoFileIfChanged,
  putRepoFile,
  updateJsonRepoFileWithRetry,
  verifyApiKey,
  jsonResp,
  notifyBale,
};

export default {
  async fetch(request, env, ctx) {
    try {
      const url = new URL(request.url);
      if (request.method === "GET" && url.pathname === "/api/audit/latest") {
        try {
          const af = await getRepoFile(env, env.HUB_REPO || "task-hub", "ledger/audit-summary-latest.json", env.HUB_BRANCH || "main");
          return new Response(af.text, { status: 200, headers: { "Content-Type": "application/json; charset=utf-8" } });
        } catch (e) {
          return jsonResp({ ok: false, error: "AUDIT_SUMMARY_UNAVAILABLE", detail: String(e) }, 404);
        }
      }
      if (request.method === "POST" && url.pathname === "/api/audit/notify-infra") {
        const sigHdr = request.headers.get("X-MetaRang-Signature-256") || "";
        const tsHdr = (request.headers.get("X-MetaRang-Timestamp") || "").trim();
        const rawText = await request.text();
        let authed = verifyApiKey(request, env);
        if (!authed && sigHdr && env.XP_AWARD_HMAC_SECRET) {
          const signInput = tsHdr ? `${tsHdr}.${rawText}` : rawText;
          authed = await verifyHmacSha256(signInput, sigHdr, env.XP_AWARD_HMAC_SECRET);
        }
        if (!authed) return jsonResp({ ok: false, error: "UNAUTHORIZED_AUDIT_ENGINE" }, 401);
        const body = JSON.parse(rawText || "{}");
        const msg = String(body.text || "").trim();
        if (!msg) return jsonResp({ ok: false, error: "EMPTY_ALERT_TEXT" }, 400);
        if (env.BALE_ROUTER) {
          await env.BALE_ROUTER.notifyInfraAudit(msg, { audit_version: body.audit_version || "ALERT" });
        }
        return jsonResp({ ok: true, chat_id: "6129972728" });
      }
      if (request.method === "POST" && url.pathname === "/api/audit/ingest") {
        if (!verifyApiKey(request, env)) return jsonResp({ ok: false, error: "UNAUTHORIZED_AUDIT_ENGINE" }, 401);
        const summary = await request.json();
        if (summary.producer_repo !== "WORLD-OF-METARANG/audit-engine" || !summary.audit_version) {
          return jsonResp({ ok: false, error: "INVALID_AUDIT_SUMMARY_PAYLOAD" }, 400);
        }
        const cur = await getRepoFile(env, env.HUB_REPO || "task-hub", "ledger/audit-summary-latest.json", env.HUB_BRANCH || "main").catch(() => ({ sha: undefined }));
        await putRepoFile(
          env,
          env.HUB_REPO || "task-hub",
          "ledger/audit-summary-latest.json",
          JSON.stringify(summary, null, 2) + "\n",
          `chore(audit-ingest): record signed ${summary.audit_version}`,
          env.HUB_BRANCH || "main",
          cur.sha
        );
        if (env.BALE_ROUTER && summary.bale_report_text) {
          await env.BALE_ROUTER.notifyInfraAudit(summary.bale_report_text, { audit_version: summary.audit_version }).catch((err) => {
            console.error(JSON.stringify({ level: "error", component: "audit_ingest_notify", error: err?.message || String(err) }));
          });
        }
        return jsonResp({ ok: true, ingested_version: summary.audit_version, notified_group: "6129972728" });
      }
      if (request.method === "GET" && url.pathname === "/health") {
        return jsonResp({
          ok: true,
          service: "world-of-metarang-governance-worker",
          version: "2.6.0",
          org: env.GITHUB_ORG,
          app_configured: Boolean(env.GITHUB_APP_ID && env.GITHUB_INSTALLATION_ID && env.GITHUB_PRIVATE_KEY_PEM),
          bale_router_bound: Boolean(env.BALE_ROUTER),
          xp_webhook_fallback_configured: Boolean(env.BALE_ROUTER_XP_WEBHOOK_URL),
        });
      }
      if (request.method === "POST" && url.pathname === "/api/publish-hub-issue") {
        return await handlePublishHubIssue(request, env);
      }
      if (request.method === "POST" && url.pathname === "/api/sync-templates") {
        return await handleSyncTemplates(request, env);
      }
      if (request.method === "POST" && url.pathname === "/api/sync-pr-templates") {
        if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
        return jsonResp(await syncPrTemplatesFromCiActions(env));
      }
      if (request.method === "POST" && url.pathname === "/api/dispatch-task") {
        return await handleDispatchTask(request, env);
      }
      if (request.method === "POST" && url.pathname === "/api/media/publish") {
        return await handleExternalMediaPublish(request, env, MEDIA_HELPERS);
      }
      if (request.method === "POST" && url.pathname === "/api/media/sync-now") {
        if (!verifyApiKey(request, env)) return jsonResp({ error: "Unauthorized" }, 401);
        const res = await processNextQueuedDiscussionTick(env, MEDIA_HELPERS, { forceRefresh: true }).catch((e) => ({ ok: false, error: String(e?.message || e) }));
        if (new Date().getUTCMinutes() % 30 < 10) await runMediaCronTick(env, MEDIA_HELPERS);
        return jsonResp(res);
      }
      if (request.method === "POST" && url.pathname === "/api/sheets-merge-dispatch") return await handleSheetsMergeDispatch(request, env, ctx, ghFetch);
      if (request.method === "POST" && url.pathname === "/api/apps-script-telemetry") return await handleAppsScriptTelemetry(request, env);
      if (request.method === "POST" && url.pathname === "/api/dao-prompt-vote") {
        if (!verifyApiKey(request, env)) return jsonResp({ ok: false, error: "Unauthorized" }, 401);
        return jsonResp(await handleDaoPromptWebhookOrVote("api-vote", await request.json(), env, ghFetch));
      }
      if (request.method === "POST" && url.pathname === "/api/github-webhook") {
        return await handleGithubWebhook(request, env, ctx);
      }
      return jsonResp({ error: "Not Found" }, 404);
    } catch (err) {
      return jsonResp({ error: err.message }, 500);
    }
  },
  async scheduled(_event, env) {
    console.log("WORLD-OF-METARANG Governance Cron tick:", new Date().toISOString(), env.GITHUB_ORG);
    try {
      const res = await processNextQueuedDiscussionTick(env, MEDIA_HELPERS).catch((e) => ({ ok: false, error: String(e?.message || e) }));
      if (new Date().getUTCMinutes() % 30 < 10) await runMediaCronTick(env, MEDIA_HELPERS);
      console.log("Media Cron completed:", JSON.stringify(res));
      const hbRes = await runHeartbeatAutoWakeup(env, ghFetch).catch((e) => ({ ok: false, error: String(e?.message || e) }));
      if (hbRes?.dispatchedIds?.length) console.log("Heartbeat Auto-Wakeup dispatched:", JSON.stringify(hbRes));
      // Daily Self-Healing Sync (strictly ONCE at 03:00-03:09 UTC): reconcile PR templates
      const now = new Date();
      if (now.getUTCHours() === 3 && now.getUTCMinutes() < 10) {
        const tplRes = await syncPrTemplatesFromCiActions(env);
        console.log("Daily Self-Healing Sync:", JSON.stringify({ tplRes }));
      }
    } catch (err) {
      console.error("Media Cron error:", err.message);
    }
  },
};

import { handleDaoPromptWebhookOrVote } from "./dao-prompt-voting.js";
import { runHeartbeatAutoWakeup } from "./heartbeat-auto-wakeup.js";
import { handleAppsScriptTelemetry, handleSheetsMergeDispatch } from "./sheets-merge-dispatcher.js";


async function handleAutoApproveGreenPr(request, env) {
  const auth = request.headers.get("Authorization") || "";
  if (!env.WORKER_API_KEY || !constantTimeEqualSync(auth, `Bearer ${env.WORKER_API_KEY}`)) {
    return jsonResp({ ok: false, error: "UNAUTHORIZED" }, 401);
  }
  const body = await request.json();
  const repo = String(body.repo || "").trim().split("/").pop();
  const prNumber = Number(body.pr_number || 0);
  if (!repo || !prNumber) {
    return jsonResp({ ok: false, error: "MISSING_REPO_OR_PR" }, 400);
  }

  let pr;
  try {
    pr = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/pulls/${prNumber}`);
  } catch (err) {
    return jsonResp({ ok: false, error: "PR_NOT_FOUND", detail: err?.message || String(err) }, 404);
  }
  if (!pr || pr.state !== "open") {
    return jsonResp({ ok: false, error: "PR_NOT_OPEN", state: pr?.state || null }, 409);
  }
  let actorPolicy = evaluateAutoApproveActorPolicy({ pr, repoSlug: repo });
  let reviews = [];
  if (!actorPolicy.allowed && isVerifiedBot1001User(pr.user) && pr.draft !== true) {
    try {
      const [regFile, revData, filesData, issComments, revComments] = await Promise.all([
        getRepoFile(env, env.HUB_REPO || "task-hub", "schema/repo-registry.json", env.HUB_BRANCH || "main"),
        ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/pulls/${prNumber}/reviews?per_page=100`),
        ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/pulls/${prNumber}/files?per_page=100`),
        ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/issues/${prNumber}/comments?per_page=100`),
        ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/pulls/${prNumber}/comments?per_page=100`),
      ]);
      reviews = Array.isArray(revData) ? revData : [];
      actorPolicy = evaluateAutoApproveActorPolicy({
        pr,
        repoSlug: repo,
        repoEntry: findRegistryRepoEntry(JSON.parse(regFile?.text || "{}"), repo),
        reviews,
        issueComments: Array.isArray(issComments) ? issComments : [],
        reviewComments: Array.isArray(revComments) ? revComments : [],
        changedFiles: Array.isArray(filesData) ? filesData : [],
      });
    } catch (ctxErr) {
      return jsonResp({ ok: false, error: "BOT_POLICY_CONTEXT_FETCH_FAILED", detail: ctxErr?.message || String(ctxErr) }, 502);
    }
  }
  if (!actorPolicy.allowed) {
    return jsonResp({
      ok: false,
      error: actorPolicy.reasonCode || "FORBIDDEN_NON_OWNER_PR",
      reason_code: actorPolicy.reasonCode || "FORBIDDEN_NON_OWNER_PR",
      findings: actorPolicy.findings || [],
      message: "Governance App auto-approval requires @hosseinqadiri or AUTON-03/AUTON-06 eligible BOT-1001 staging PR.",
    }, 403);
  }

  const headSha = pr.head.sha;
  let checksData;
  try {
    checksData = await ghFetch(env, buildLatestCheckRunsEndpoint(env.GITHUB_ORG, repo, headSha));
  } catch (err) {
    return jsonResp({ ok: false, error: "CHECKS_FETCH_FAILED", detail: err?.message || String(err) }, 502);
  }
  const gateEval = actorPolicy.actorKind === "bot-1001-staging"
    ? evaluateFiveGateAutoApproveCheckRuns(checksData?.check_runs)
    : evaluateAutoApproveCheckRuns(checksData?.check_runs);
  if (!gateEval.eligible) {
    return jsonResp(gateEval.payload, gateEval.statusCode);
  }
  const existingApproval = hasExistingGovernanceAppApproval(reviews, headSha);
  if (existingApproval) {
    return jsonResp({
      ok: true,
      already_approved: true,
      actor_kind: actorPolicy.actorKind,
      review_id: existingApproval.id || null,
      head_sha: headSha,
      verified_gates: gateEval.verified,
    });
  }
  const verified = gateEval.verified;

  const auditRows = verified.map((v) => `| \`${v.gate}\` | ✅ \`success\` | [Check Run #${v.id}](${v.url}) |`).join("\n");
  const gateCountLabel = verified.length === 5 ? "۵" : "۴";
  const reviewBody = [
    "### 🛡️ تاییدیه خودکار ممیزی حاکمیتی (`WORLD-OF-METARANG Governance App`)",
    "",
    `تمامی ${gateCountLabel} دروازه اجباری کنترل کیفیت، تست، امنیت (Zero-Override) و انطباق مشخصات هوش مصنوعی روی کامیت \`${headSha.slice(0, 8)}\` با موفقیت کامل پاس شدند:`,
    "",
    "| دروازه حاکمیتی (Hard Gate) | وضعیت | لینک لاگ ممیزی |",
    "| :--- | :---: | :--- |",
    auditRows,
    "",
    "_Approved automatically by WORLD-OF-METARANG Governance App per Organization Branch Protection Standard (Option A — Zero `--admin` Bypass)._",
  ].join("\n");

  let revJson;
  try {
    revJson = await ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/pulls/${prNumber}/reviews`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        commit_id: headSha,
        event: "APPROVE",
        body: reviewBody,
      }),
    });
  } catch (err) {
    return jsonResp({ ok: false, error: "REVIEW_POST_FAILED", detail: err?.message || String(err) }, 502);
  }
  return jsonResp({ ok: true, actor_kind: actorPolicy.actorKind, review_id: revJson?.id || null, head_sha: headSha, verified_gates: verified });
}

export {
  verifyApiKey,
  verifyGithubSignature,
  handleGithubWebhook,
  handleAutoApproveGreenPr,
  notifyBale,
  claimUnclaimedProfileOnMerge,
  reconcileAccountabilityRemediationOnMerge,
  applyRemediationToAccountabilityLog,
  formatHubIssueRef,
  runPullRequestArbitration,
  handlePullRequestClosedUnblockQueue,
  getRepoFile,
  getRepoFileIfChanged,
  updateJsonRepoFileWithRetry,
  shouldFastPruneTaskHubEvent,
};
