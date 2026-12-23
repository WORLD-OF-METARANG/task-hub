/**
 * WORLD-OF-METARANG — Modular GitHub Ledger I/O, >1 MiB Blob Fallback, 409 Retry & Webhook Pruning
 * Wave 1 (`MR-AUTON-W1-CF-BURN-AND-LEDGER-RESCUE`). Strictly <= 140 LOC (`AE-MOD-01`).
 */

export const TASK_HUB_ALLOWED_WEBHOOK_EVENTS = Object.freeze([
  "repository", "issues", "issue_comment", "pull_request", "pull_request_review", "pull_request_review_comment",
  "workflow_run", "star", "discussion", "discussion_comment", "release",
]);

export const TASK_HUB_ALLOWED_EVENTS_SET = new Set(TASK_HUB_ALLOWED_WEBHOOK_EVENTS);

export const TASK_HUB_PRUNED_WEBHOOK_EVENTS = Object.freeze([
  "check_run", "check_suite", "workflow_job", "status", "push",
  "deployment", "deployment_status", "page_build", "ping",
  "fork", "watch", "commit_comment", "create", "delete",
]);

export const TASK_HUB_PRUNED_EVENTS_SET = new Set(TASK_HUB_PRUNED_WEBHOOK_EVENTS);

export function shouldFastPruneTaskHubEvent(eventName) {
  const evt = String(eventName || "").trim().toLowerCase();
  if (!evt) return true;
  if (TASK_HUB_PRUNED_EVENTS_SET.has(evt)) return true;
  return !TASK_HUB_ALLOWED_EVENTS_SET.has(evt);
}

export function isTooLargeContentsError(errOrStatus, rawText = "") {
  const status = typeof errOrStatus === "number" ? errOrStatus : Number(errOrStatus?.status || 0);
  const msg = typeof errOrStatus === "string"
    ? errOrStatus
    : `${errOrStatus?.message || ""} ${rawText || ""}`;
  const lower = msg.toLowerCase();
  const has403 = status === 403 || /\b403\b/.test(lower);
  return (
    has403 &&
    (lower.includes("too_large") ||
      lower.includes("too large") ||
      lower.includes("blobs up to 1 mb") ||
      lower.includes("1 mb in size"))
  );
}

export function isConflict409Error(err) {
  const msg = String(err?.message || err || "").toLowerCase();
  return msg.includes("409") || msg.includes("does not match") || msg.includes("conflict");
}

export async function resolveBlobViaGitTree(env, ghFetchFn, repo, filePath, branch = "main") {
  const cleanPath = String(filePath || "").replace(/^\/+/, "");
  const slashIdx = cleanPath.lastIndexOf("/");
  const parentDir = slashIdx > 0 ? cleanPath.slice(0, slashIdx) : "";
  const baseName = slashIdx >= 0 ? cleanPath.slice(slashIdx + 1) : cleanPath;
  const org = env.GITHUB_ORG || "WORLD-OF-METARANG";

  let matchedSha = "";
  const treeSpec = parentDir ? `${branch}:${parentDir}` : branch;
  try {
    const dirTree = await ghFetchFn(env, `/repos/${org}/${repo}/git/trees/${encodeURIComponent(treeSpec)}`);
    const entry = (Array.isArray(dirTree?.tree) ? dirTree.tree : []).find(
      (n) => n?.path === baseName && n?.type === "blob" && n?.sha
    );
    if (entry?.sha) matchedSha = entry.sha;
  } catch (dirErr) {
    console.warn(JSON.stringify({ component: "blob_tree_lookup", repo, filePath: cleanPath, stage: "parent_tree", error: dirErr?.message || String(dirErr) }));
  }

  if (!matchedSha) {
    const fullTree = await ghFetchFn(env, `/repos/${org}/${repo}/git/trees/${encodeURIComponent(branch)}?recursive=1`);
    const entry = (Array.isArray(fullTree?.tree) ? fullTree.tree : []).find(
      (n) => n?.path === cleanPath && n?.type === "blob" && n?.sha
    );
    if (entry?.sha) matchedSha = entry.sha;
  }

  if (!matchedSha) {
    throw new Error(`Git tree blob SHA not found for ${org}/${repo}:${branch}/${cleanPath}`);
  }

  const blob = await ghFetchFn(env, `/repos/${org}/${repo}/git/blobs/${matchedSha}`);
  return { sha: blob?.sha || matchedSha, content: blob?.content || "", encoding: blob?.encoding || "base64" };
}

export async function updateJsonRepoFileWithRetry(
  env,
  io,
  { repo, path, branch = "main", commitMessage, mutate, maxAttempts = 4, compact = false } = {}
) {
  let lastErr = null;
  for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
    const file = await io.getRepoFile(env, repo, path, branch);
    const doc = JSON.parse(file.text);
    const outcome = await mutate(doc, file, attempt);
    if (outcome && outcome.skip) {
      return { skipped: true, attempts: attempt, ...outcome };
    }
    const nextDoc = outcome && outcome.doc !== undefined ? outcome.doc : doc;
    const msg = typeof commitMessage === "function" ? commitMessage(nextDoc, outcome) : commitMessage;
    const serialized = compact
      ? `${JSON.stringify(nextDoc)}\n`
      : `${JSON.stringify(nextDoc, null, 2)}\n`;
    try {
      const putRes = await io.putRepoFile(env, repo, path, serialized, msg, branch, file.sha);
      return { skipped: false, attempts: attempt, doc: nextDoc, sha: putRes?.content?.sha || file.sha, outcome };
    } catch (err) {
      lastErr = err;
      if (attempt === maxAttempts || !isConflict409Error(err)) {
        throw err;
      }
      console.warn(JSON.stringify({ component: "ledger_put_retry", repo, path, attempt, error: err?.message || String(err) }));
    }
  }
  throw lastErr || new Error(`Failed updating ${repo}/${path} after ${maxAttempts} attempts`);
}

export function appendSkipCi(commitMessage) {
  const base = String(commitMessage || "").trim();
  if (!base) return "[skip ci]";
  return /\[skip ci\]/i.test(base) ? base : `${base} [skip ci]`;
}

export function slimQueueDocForOperationalWrite(queueDoc) {
  const items = Array.isArray(queueDoc?.items) ? queueDoc.items : [];
  const slimItems = items.map((raw) => {
    if (!raw || typeof raw !== "object") return raw;
    const { issueBody, prBody, repoEntry, rawRenderedBody, ...rest } = raw;
    if (rest.bale_notified === true) {
      delete rest.bale_last_error;
    }
    return rest;
  });
  return `${JSON.stringify({ ...queueDoc, items: slimItems })}\n`;
}
