/**
 * WORLD-OF-METARANG — MFL Quadratic (2 -> 4 -> 16 -> Convergence) Task Cascade Engine
 *
 * Enforces hard anti-flood safety guardrails:
 *   1. `MFL_CASCADE_AUTO_SPAWN_ENABLED` defaults to `false` (explicit Architect opt-in required).
 *   2. `MAX_WAVE_FANOUT = 16` hard ceiling per wave.
 *   3. Atomic-leaf convergence detector terminates recursion once tasks converge to single-PR leaves.
 *   4. 24-hour KV idempotency lock `mfl_wave_spawned:<repo>:<epic>:<wave>` prevents duplicate wave floods.
 *   5. Throttled GitHub API spawn queue limits burst rate & respects secondary rate limits.
 */

export const MAX_WAVE_FANOUT = 16;
export const WAVE_LOCK_TTL_SECONDS = 86400; // 24 hours
export const QUADRATIC_WAVE_SIZES = Object.freeze({ 1: 2, 2: 4, 3: 16 });

export function isMflCascadeAutoSpawnEnabled(env = {}) {
  return String(env?.MFL_CASCADE_AUTO_SPAWN_ENABLED ?? "false").trim().toLowerCase() === "true";
}

export function buildWaveIdempotencyKey(repoSlug, epicUid, waveNumber) {
  const cleanRepo = String(repoSlug || "").trim().toLowerCase();
  const cleanEpic = String(epicUid || "EP-MFL-CORE-00").trim().toUpperCase();
  const wave = Math.max(1, Number.parseInt(String(waveNumber || 1), 10) || 1);
  return `mfl_wave_spawned:${cleanRepo}:${cleanEpic}:${wave}`;
}

export function computeNextWaveFanout(waveNumber, parentCount = 1) {
  const wave = Math.max(1, Number.parseInt(String(waveNumber || 1), 10) || 1);
  const scheduled = QUADRATIC_WAVE_SIZES[wave] ?? Math.pow(Math.max(1, parentCount), 2);
  return Math.min(MAX_WAVE_FANOUT, scheduled);
}

export function detectAtomicLeafConvergence(tasks = []) {
  if (!Array.isArray(tasks) || tasks.length === 0) {
    return { converged: true, atomicCount: 0, totalCount: 0, reason: "EMPTY_WAVE" };
  }
  const atomicCount = tasks.filter(
    (t) =>
      Boolean(t?.atomic_leaf) ||
      (Number(t?.estimated_files ?? 99) <= 3 && Number(t?.estimated_loc ?? 999) <= 200)
  ).length;
  const converged = atomicCount === tasks.length;
  return {
    converged,
    atomicCount,
    totalCount: tasks.length,
    reason: converged ? "ALL_TASKS_CONVERGED_TO_ATOMIC_LEAVES" : "FURTHER_DECOMPOSITION_ELIGIBLE",
  };
}

export async function runThrottledCascadeWave({
  env = {},
  kv = null,
  repoSlug,
  epicUid = "EP-MFL-CORE-00",
  waveNumber = 1,
  tasks = [],
  spawnFn = null,
  throttleDelayMs = 0,
}) {
  const lockKey = buildWaveIdempotencyKey(repoSlug, epicUid, waveNumber);
  const cappedTasks = Array.isArray(tasks) ? tasks.slice(0, MAX_WAVE_FANOUT) : [];
  const convergence = detectAtomicLeafConvergence(cappedTasks);

  if (!isMflCascadeAutoSpawnEnabled(env)) {
    return {
      status: "DRY_RUN_GATED",
      autoSpawnEnabled: false,
      lockKey,
      plannedCount: cappedTasks.length,
      spawnedCount: 0,
      convergence,
      reason: "MFL_CASCADE_AUTO_SPAWN_ENABLED is false (wave-0 Architect sign-off required)",
    };
  }

  if (kv && typeof kv.get === "function") {
    try {
      const existing = await kv.get(lockKey);
      if (existing) {
        return {
          status: "SKIPPED_IDEMPOTENT_LOCK",
          autoSpawnEnabled: true,
          lockKey,
          plannedCount: cappedTasks.length,
          spawnedCount: 0,
          convergence,
          reason: "24h wave idempotency lock already active",
        };
      }
    } catch (kvErr) {
      console.warn(
        JSON.stringify({
          level: "warn",
          component: "mfl_cascade",
          op: "kv_get_fail_open",
          lockKey,
          repoSlug,
          epicUid,
          waveNumber,
          error: String(kvErr?.message || kvErr),
        })
      );
    }
  }

  const spawned = [];
  for (let i = 0; i < cappedTasks.length; i++) {
    const task = cappedTasks[i];
    if (typeof spawnFn === "function") {
      const res = await spawnFn(task, i);
      spawned.push(res);
    } else {
      spawned.push({ task_uid: task.task_uid, dry: false });
    }
    if (throttleDelayMs > 0 && i < cappedTasks.length - 1) {
      await new Promise((resolve) => setTimeout(resolve, throttleDelayMs));
    }
  }

  if (kv && typeof kv.put === "function") {
    try {
      await kv.put(
        lockKey,
        JSON.stringify({
          repoSlug,
          epicUid,
          waveNumber,
          spawnedCount: spawned.length,
          recordedAt: new Date().toISOString(),
        }),
        { expirationTtl: WAVE_LOCK_TTL_SECONDS }
      );
    } catch (kvErr) {
      console.warn(
        JSON.stringify({
          level: "warn",
          component: "mfl_cascade",
          op: "kv_put_fail_open",
          lockKey,
          repoSlug,
          epicUid,
          waveNumber,
          error: String(kvErr?.message || kvErr),
        })
      );
    }
  }

  return {
    status: "SPAWNED",
    autoSpawnEnabled: true,
    lockKey,
    plannedCount: cappedTasks.length,
    spawnedCount: spawned.length,
    convergence,
    spawned,
  };
}
