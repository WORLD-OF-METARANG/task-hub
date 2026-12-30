/**
 * Cross-isolate idempotency guard for `📣🎬 بسته خبری` media Bale cards (MR-FIX-TH-MEDIA-DEDUP-AND-WAVE03-INTAKE-01).
 *
 * Three claim layers, checked in order before any Bale transport call:
 *   1. Persisted ledger flag  — `item.bale_dispatch_keys` already contains the dispatch key.
 *   2. Persistent Worker KV    — optional `env.MEDIA_DISPATCH_KV` / `env.DEDUP_KV` binding (24h TTL claim).
 *   3. In-memory mutex         — same-isolate concurrent callers await the single in-flight promise.
 *
 * The KV claim is released ONLY on hard transport failure (thrown error / HTTP 5xx / network error),
 * so a router-acknowledged send can never be replayed by a concurrent isolate or cron retry.
 */
export const MEDIA_DISPATCH_TTL_SECONDS = 86400;
const INFLIGHT = new Map();
const TRANSPORT_ERR_RE = /(fetch|network|timeout|timed out|ECONN|socket|transport|\b5\d\d\b)/i;

export function mediaDispatchKey(item, lifecycleStage) {
  const cid = String(item?.canonicalId || "").trim();
  const disc = Number(item?.discussionNumber || 0) || 0;
  const stage = String(lifecycleStage || "OPEN").toUpperCase();
  if (!cid && !disc) return "";
  return `media_bale_sent:${cid || "NOCID"}:${disc || "NEW"}:${stage}`;
}

export function resolveMediaDedupKv(env) {
  const kv = env?.MEDIA_DISPATCH_KV || env?.DEDUP_KV || null;
  return kv && typeof kv.get === "function" && typeof kv.put === "function" ? kv : null;
}

export function isHardTransportFailure(result) {
  if (!result || result.thrown) return true;
  if (result.ok) return false;
  const status = Number(result?.response?.status || result?.status || 0);
  if (status >= 500) return true;
  return TRANSPORT_ERR_RE.test(String(result?.error || ""));
}

function hasLedgerFlag(item, key) {
  return Array.isArray(item?.bale_dispatch_keys) && item.bale_dispatch_keys.includes(key);
}

function persistLedgerFlag(item, key) {
  if (!item || typeof item !== "object") return;
  const keys = Array.isArray(item.bale_dispatch_keys) ? item.bale_dispatch_keys : [];
  if (!keys.includes(key)) keys.push(key);
  item.bale_dispatch_keys = keys.slice(-8);
}

async function safeKv(fn) {
  try { return await fn(); } catch { return null; }
}

/**
 * Wraps a raw sender `send()` with ledger + KV + memory idempotency.
 * Returns the sender result, or `{ ok: true, deduped: <layer> }` when an earlier claim exists.
 */
export async function withMediaDispatchIdempotency(item, env, lifecycleStage, send) {
  const key = mediaDispatchKey(item, lifecycleStage);
  if (!key) return send();
  if (hasLedgerFlag(item, key)) return { ok: true, deduped: "LEDGER", key };
  if (INFLIGHT.has(key)) {
    const prior = await INFLIGHT.get(key);
    return { ...prior, deduped: "MEMORY_INFLIGHT", key };
  }
  const run = (async () => {
    const kv = resolveMediaDedupKv(env);
    const token = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
    if (kv) {
      const existing = await safeKv(() => kv.get(key));
      if (existing) return { ok: true, deduped: "KV", key };
      await safeKv(() => kv.put(key, token, { expirationTtl: MEDIA_DISPATCH_TTL_SECONDS }));
      const readBack = await safeKv(() => kv.get(key));
      if (readBack && readBack !== token) return { ok: true, deduped: "KV_RACE_LOST", key };
    }
    let res;
    try {
      res = await send();
    } catch (err) {
      res = { ok: false, thrown: true, error: String(err?.message || err).slice(0, 220) };
    }
    if (res?.skipped || isHardTransportFailure(res)) {
      if (kv) await safeKv(() => kv.delete(key));
    } else if (res?.ok) {
      persistLedgerFlag(item, key);
    }
    return { ...res, key };
  })();
  INFLIGHT.set(key, run);
  try {
    return await run;
  } finally {
    INFLIGHT.delete(key);
  }
}

export function __resetMediaDispatchInflightForTests() {
  INFLIGHT.clear();
}
