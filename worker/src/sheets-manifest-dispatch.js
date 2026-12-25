/**
 * WORLD-OF-METARANG — Real-Time Sheets Manifest Refresh Dispatcher
 * Task-UID: MR-GOV-SHEETS-MANIFEST-FAST-SYNC-01
 *
 * Dispatches `refresh-sheets-manifest.yml` via GitHub Actions `workflow_dispatch`
 * after final worker `[skip ci]` mutations to `ledger/discussions-publication-queue.json`.
 * Strictly <= 140 LOC (`AE-MOD-01`) and 0 Cloudflare KV reads/writes (`GOV-EDGE-08`).
 */

export const MANIFEST_DISPATCH_COOLDOWN_MS = 5000;
export const MANIFEST_REASON_ALLOWLIST_RE = /^[A-Za-z0-9._:-]{0,80}$/;

const lastDispatchByTarget = new Map();
const MAX_TRACKED_TARGETS = 16;

export function resetManifestDispatchCooldownForTests() {
  lastDispatchByTarget.clear();
}

export function sanitizeManifestRefreshReason(rawReason = "media-queue-update") {
  const trimmed = String(rawReason ?? "").trim();
  if (!trimmed) return "media-queue-update";
  if (MANIFEST_REASON_ALLOWLIST_RE.test(trimmed)) return trimmed;
  const scrubbed = trimmed
    .replace(/[^A-Za-z0-9._:-]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 80);
  return scrubbed || "media-queue-update";
}

export async function triggerSheetsManifestRefresh(
  env,
  helpers,
  { reason = "media-queue-update", nowMs = Date.now(), cooldownMs = MANIFEST_DISPATCH_COOLDOWN_MS } = {}
) {
  if (!helpers || typeof helpers.ghFetch !== "function") {
    return {
      dispatched: false,
      skipped: true,
      reason: "gh_fetch_unavailable",
      kv_reads: 0,
      kv_writes: 0,
    };
  }

  const org = String(env?.GITHUB_ORG || "WORLD-OF-METARANG").trim() || "WORLD-OF-METARANG";
  const hubRepo = String(env?.HUB_REPO || "task-hub").replace(/^WORLD-OF-METARANG\//i, "").trim() || "task-hub";
  const hubBranch = String(env?.HUB_BRANCH || "main").trim() || "main";
  const safeReason = sanitizeManifestRefreshReason(reason);
  const endpoint = `/repos/${org}/${hubRepo}/actions/workflows/refresh-sheets-manifest.yml/dispatches`;
  const targetKey = `${org}/${hubRepo}@${hubBranch}`;
  const currentMs = Number.isFinite(Number(nowMs)) ? Number(nowMs) : Date.now();
  const effectiveCooldownMs = Number.isFinite(Number(cooldownMs)) && Number(cooldownMs) >= 0
    ? Number(cooldownMs)
    : MANIFEST_DISPATCH_COOLDOWN_MS;

  const prevMs = lastDispatchByTarget.get(targetKey);
  if (prevMs !== undefined && currentMs >= prevMs && currentMs - prevMs < effectiveCooldownMs) {
    return {
      dispatched: false,
      throttled: true,
      reason: "cooldown_active",
      endpoint,
      ref: hubBranch,
      safeReason,
      kv_reads: 0,
      kv_writes: 0,
    };
  }

  if (lastDispatchByTarget.size >= MAX_TRACKED_TARGETS && !lastDispatchByTarget.has(targetKey)) {
    const oldestKey = lastDispatchByTarget.keys().next().value;
    if (oldestKey !== undefined) lastDispatchByTarget.delete(oldestKey);
  }
  lastDispatchByTarget.set(targetKey, currentMs);

  try {
    await helpers.ghFetch(env, endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ref: hubBranch,
        inputs: { reason: safeReason },
      }),
    });
    return {
      dispatched: true,
      endpoint,
      ref: hubBranch,
      reason: safeReason,
      kv_reads: 0,
      kv_writes: 0,
    };
  } catch (err) {
    const errorMessage = String(err?.message || err).slice(0, 300);
    console.warn(
      JSON.stringify({
        level: "warn",
        component: "sheets_manifest_dispatch",
        endpoint,
        ref: hubBranch,
        reason: safeReason,
        error: errorMessage,
      })
    );
    return {
      dispatched: false,
      error: errorMessage,
      endpoint,
      ref: hubBranch,
      reason: safeReason,
      kv_reads: 0,
      kv_writes: 0,
    };
  }
}
