import test from "node:test";
import assert from "node:assert/strict";
import {
  MAX_WAVE_FANOUT,
  WAVE_LOCK_TTL_SECONDS,
  buildWaveIdempotencyKey,
  computeNextWaveFanout,
  detectAtomicLeafConvergence,
  isMflCascadeAutoSpawnEnabled,
  runThrottledCascadeWave,
} from "../src/mfl-cascade.js";

test("MFL_CASCADE_AUTO_SPAWN_ENABLED defaults to false and blocks live issue floods", async () => {
  assert.equal(isMflCascadeAutoSpawnEnabled({}), false);
  assert.equal(isMflCascadeAutoSpawnEnabled({ MFL_CASCADE_AUTO_SPAWN_ENABLED: "false" }), false);
  assert.equal(isMflCascadeAutoSpawnEnabled({ MFL_CASCADE_AUTO_SPAWN_ENABLED: "true" }), true);

  let called = 0;
  const res = await runThrottledCascadeWave({
    env: {},
    repoSlug: "ai-npc-engine",
    epicUid: "EP-MFL-CORE-00",
    waveNumber: 1,
    tasks: [{ task_uid: "MR-MFL-1" }, { task_uid: "MR-MFL-2" }],
    spawnFn: async () => {
      called += 1;
      return { ok: true };
    },
  });
  assert.equal(res.status, "DRY_RUN_GATED");
  assert.equal(res.spawnedCount, 0);
  assert.equal(called, 0);
});

test("enforces MAX_WAVE_FANOUT=16, 24h KV idempotency lock, and atomic-leaf convergence", async () => {
  assert.equal(MAX_WAVE_FANOUT, 16);
  assert.equal(WAVE_LOCK_TTL_SECONDS, 86400);
  assert.equal(computeNextWaveFanout(1), 2);
  assert.equal(computeNextWaveFanout(2), 4);
  assert.equal(computeNextWaveFanout(3), 16);
  assert.equal(computeNextWaveFanout(4, 16), 16);
  assert.equal(
    buildWaveIdempotencyKey("ai-npc-engine", "EP-MFL-CORE-00", 3),
    "mfl_wave_spawned:ai-npc-engine:EP-MFL-CORE-00:3"
  );

  const kvStore = new Map();
  let lastOpts = null;
  const mockKv = {
    async get(k) { return kvStore.get(k) ?? null; },
    async put(k, v, opts) { kvStore.set(k, v); lastOpts = opts; },
  };

  const oversizedTasks = Array.from({ length: 25 }, (_, i) => ({
    task_uid: `MR-MFL-W3-${i + 1}`,
    estimated_files: 2,
    estimated_loc: 80,
    atomic_leaf: true,
  }));

  const first = await runThrottledCascadeWave({
    env: { MFL_CASCADE_AUTO_SPAWN_ENABLED: "true" },
    kv: mockKv,
    repoSlug: "ai-npc-engine",
    epicUid: "EP-MFL-CORE-00",
    waveNumber: 3,
    tasks: oversizedTasks,
    spawnFn: async (t) => ({ spawned: t.task_uid }),
  });

  assert.equal(first.status, "SPAWNED");
  assert.equal(first.spawnedCount, 16);
  assert.equal(first.convergence.converged, true);
  assert.equal(lastOpts.expirationTtl, 86400);

  // Second run inside 24h must be blocked by idempotency lock
  const second = await runThrottledCascadeWave({
    env: { MFL_CASCADE_AUTO_SPAWN_ENABLED: "true" },
    kv: mockKv,
    repoSlug: "ai-npc-engine",
    epicUid: "EP-MFL-CORE-00",
    waveNumber: 3,
    tasks: oversizedTasks,
    spawnFn: async () => {
      throw new Error("Should not spawn while locked");
    },
  });
  assert.equal(second.status, "SKIPPED_IDEMPOTENT_LOCK");
  assert.equal(second.spawnedCount, 0);

  const nonAtomic = detectAtomicLeafConvergence([{ estimated_files: 10, estimated_loc: 500 }]);
  assert.equal(nonAtomic.converged, false);
});
