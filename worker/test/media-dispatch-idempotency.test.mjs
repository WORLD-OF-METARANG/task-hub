import test from "node:test";
import assert from "node:assert/strict";
import { dispatchMediaCardToBale } from "../src/staged-publication-queue.js";
import {
  mediaDispatchKey,
  isHardTransportFailure,
  withMediaDispatchIdempotency,
  __resetMediaDispatchInflightForTests,
} from "../src/media-dispatch-idempotency.js";

function makeKv() {
  const store = new Map();
  return {
    store,
    async get(k) { return store.has(k) ? store.get(k) : null; },
    async put(k, v) { store.set(k, v); },
    async delete(k) { store.delete(k); },
  };
}

function item466() {
  return {
    canonicalId: "DISC-466",
    discussionNumber: 466,
    discussionUrl: "https://github.com/orgs/WORLD-OF-METARANG/discussions/466",
    status: "PUBLISHED",
    titleEn: "News package",
    titleFa: "بسته خبری",
    badgePrefix: "OPEN TASK",
    summaryFa: "متن",
    summaryEn: "text",
  };
}

function countingRouter(delayMs = 5, impl) {
  const calls = [];
  return {
    calls,
    BALE_ROUTER: {
      async notifyRepo(repo, text, meta) {
        calls.push({ repo, meta });
        await new Promise((r) => setTimeout(r, delayMs));
        return impl ? impl(calls.length) : { ok: true };
      },
    },
  };
}

test("dispatch key is stable per canonicalId + discussion + lifecycle stage", () => {
  assert.equal(mediaDispatchKey(item466(), "OPEN"), "media_bale_sent:DISC-466:466:OPEN");
  assert.notEqual(mediaDispatchKey(item466(), "OPEN"), mediaDispatchKey(item466(), "COMPLETED"));
  assert.equal(mediaDispatchKey({}, "OPEN"), "");
});

test("concurrent same-isolate dispatches of Discussion #466 send exactly ONE Bale card", async () => {
  __resetMediaDispatchInflightForTests();
  const r = countingRouter(20);
  const env = { BALE_ROUTER: r.BALE_ROUTER };
  const [a, b] = await Promise.all([
    dispatchMediaCardToBale(item466(), env, null),
    dispatchMediaCardToBale(item466(), env, null),
  ]);
  assert.equal(r.calls.length, 1);
  assert.equal(a.ok, true);
  assert.equal(b.ok, true);
  assert.ok(a.deduped === "MEMORY_INFLIGHT" || b.deduped === "MEMORY_INFLIGHT");
});

test("separate isolates sharing Worker KV never double-send (15:00:38 / 15:00:39 replay)", async () => {
  const kv = makeKv();
  const r = countingRouter(1);
  const env = { BALE_ROUTER: r.BALE_ROUTER, MEDIA_DISPATCH_KV: kv };
  __resetMediaDispatchInflightForTests();
  const first = await dispatchMediaCardToBale(item466(), env, null);
  __resetMediaDispatchInflightForTests(); // simulate a fresh isolate (no shared memory)
  const second = await dispatchMediaCardToBale(item466(), env, null, { forceRetry: true });
  assert.equal(first.ok, true);
  assert.equal(second.deduped, "KV");
  assert.equal(r.calls.length, 1);
  assert.ok(kv.store.has("media_bale_sent:DISC-466:466:OPEN_TASK"));
});

test("persisted ledger flag blocks replay even without a KV binding", async () => {
  __resetMediaDispatchInflightForTests();
  const r = countingRouter(1);
  const env = { BALE_ROUTER: r.BALE_ROUTER };
  const it = item466();
  await dispatchMediaCardToBale(it, env, null);
  assert.deepEqual(it.bale_dispatch_keys, ["media_bale_sent:DISC-466:466:OPEN_TASK"]);
  const again = await dispatchMediaCardToBale(it, env, null);
  assert.equal(again.deduped, "LEDGER");
  assert.equal(r.calls.length, 1);
});

test("hard transport failure releases the KV claim so the cron retry can deliver", async () => {
  __resetMediaDispatchInflightForTests();
  const kv = makeKv();
  let n = 0;
  const env = {
    MEDIA_DISPATCH_KV: kv,
    BALE_ROUTER: {
      async notifyRepo() {
        n += 1;
        if (n === 1) throw new Error("network connection lost");
        return { ok: true };
      },
    },
  };
  const failed = await dispatchMediaCardToBale(item466(), env, null);
  assert.equal(failed.ok, false);
  assert.equal(kv.store.size, 0);
  const retried = await dispatchMediaCardToBale(item466(), env, null, { forceRetry: true });
  assert.equal(retried.ok, true);
  assert.equal(n, 2);
});

test("router-acknowledged non-transport rejection keeps the claim (no blind replay)", async () => {
  __resetMediaDispatchInflightForTests();
  const kv = makeKv();
  const res = await withMediaDispatchIdempotency(item466(), { MEDIA_DISPATCH_KV: kv }, "OPEN",
    async () => ({ ok: false, error: "DUPLICATE_SUPPRESSED_BY_ROUTER" }));
  assert.equal(res.ok, false);
  assert.equal(kv.store.size, 1);
  assert.equal(isHardTransportFailure({ ok: false, error: "HTTP 503" }), true);
  assert.equal(isHardTransportFailure({ ok: false, error: "DUPLICATE_SUPPRESSED_BY_ROUTER" }), false);
});

test("unbound router (skipped) does not persist a ledger flag or KV claim", async () => {
  __resetMediaDispatchInflightForTests();
  const kv = makeKv();
  const it = item466();
  const res = await dispatchMediaCardToBale(it, { MEDIA_DISPATCH_KV: kv }, null);
  assert.equal(res.skipped, true);
  assert.equal(kv.store.size, 0);
  assert.equal(it.bale_dispatch_keys, undefined);
});
