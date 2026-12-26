/**
 * Edge Scheduled Cron Auto-Wakeup for Critical GitHub Actions Heartbeats (HB-02 < 2.0h guard).
 * Pure Cloudflare Worker Web/Edge ES Module (zero Node built-in imports, AE-MOD-01 <= 110 LOC).
 */

export const DEFAULT_CRITICAL_HEARTBEATS = Object.freeze([
  { id: "HB-01", repo: "task-hub", workflow: "build-science-resume.yml", maxAgeHours: 3.0, wakeupThresholdHours: 2.0, ref: "main" },
  { id: "HB-02", repo: "task-hub", workflow: "rca-comment-to-milestone.yml", maxAgeHours: 3.0, wakeupThresholdHours: 2.0, ref: "main" },
  { id: "HB-03", repo: "task-hub", workflow: "sync-master-google-sheet.yml", maxAgeHours: 8.0, wakeupThresholdHours: 5.0, ref: "main" },
  { id: "HB-04", repo: "task-hub", workflow: "sla-watchdog.yml", maxAgeHours: 10.0, wakeupThresholdHours: 6.5, ref: "main" },
  { id: "HB-06", repo: "audit-engine", workflow: "cyclic-audit-loop.yml", maxAgeHours: 10.0, wakeupThresholdHours: 6.5, ref: "main" },
]);

const ACTIVE_RUN_STATUSES = new Set(["queued", "in_progress", "waiting", "requested", "pending"]);

function getWakeupRing() {
  if (!globalThis.__METARANG_HB_WAKEUP_RING) {
    globalThis.__METARANG_HB_WAKEUP_RING = new Map();
  }
  return globalThis.__METARANG_HB_WAKEUP_RING;
}

export function evaluateMonitorWakeupNeed(monitor, workflowRuns, nowMs = Date.now()) {
  const runs = Array.isArray(workflowRuns) ? workflowRuns : [];
  const threshold = Number(monitor.wakeupThresholdHours ?? 2.0);
  const activeRuns = runs.filter((r) => ACTIVE_RUN_STATUSES.has(String(r?.status || "").toLowerCase()));
  if (activeRuns.length > 0) {
    return { shouldDispatch: false, ageHours: 0, thresholdHours: threshold, activeRuns: activeRuns.length, reason: "ACTIVE_OR_QUEUED_RUN_PRESENT" };
  }
  const completed = runs.filter((r) => String(r?.status || "").toLowerCase() === "completed");
  if (completed.length === 0) {
    return { shouldDispatch: true, ageHours: null, thresholdHours: threshold, activeRuns: 0, reason: "NO_COMPLETED_RUNS" };
  }
  const latest = completed[0];
  const tsRaw = String(latest?.updated_at || latest?.created_at || "");
  const parsedMs = tsRaw ? Date.parse(tsRaw) : NaN;
  if (!Number.isFinite(parsedMs)) {
    return { shouldDispatch: false, ageHours: null, thresholdHours: threshold, activeRuns: 0, reason: "INVALID_RUN_TIMESTAMP" };
  }
  const ageHours = Math.round(((nowMs - parsedMs) / 3_600_000) * 100) / 100;
  if (ageHours >= threshold) {
    return { shouldDispatch: true, ageHours, thresholdHours: threshold, activeRuns: 0, reason: "THRESHOLD_EXCEEDED" };
  }
  return { shouldDispatch: false, ageHours, thresholdHours: threshold, activeRuns: 0, reason: "FRESH_HEARTBEAT" };
}

export async function runHeartbeatAutoWakeup(env, ghFetchFn, options = {}) {
  const org = String(options.org || env?.GITHUB_ORG || "WORLD-OF-METARANG").trim();
  const monitors = Array.isArray(options.monitors) && options.monitors.length > 0 ? options.monitors : DEFAULT_CRITICAL_HEARTBEATS;
  const nowMs = Number.isFinite(options.nowMs) ? options.nowMs : Date.now();
  const cooldownMs = Number.isFinite(options.cooldownMs) ? options.cooldownMs : 15 * 60 * 1000;
  const ring = options.cooldownMap instanceof Map ? options.cooldownMap : getWakeupRing();

  const checked = [];
  const dispatched = [];

  for (const mon of monitors) {
    const key = `${org}/${mon.repo}/${mon.workflow}`;
    const lastWake = ring.get(key) || 0;
    if (cooldownMs > 0 && nowMs - lastWake < cooldownMs) {
      checked.push({ id: mon.id, repo: mon.repo, workflow: mon.workflow, dispatched: false, reason: "COOLDOWN_ACTIVE" });
      continue;
    }
    try {
      const listRes = await ghFetchFn(env, `/repos/${org}/${mon.repo}/actions/workflows/${mon.workflow}/runs?per_page=5`);
      if (!listRes.ok) {
        checked.push({ id: mon.id, repo: mon.repo, workflow: mon.workflow, dispatched: false, reason: `RUNS_HTTP_${listRes.status}` });
        continue;
      }
      const payload = await listRes.json();
      const verdict = evaluateMonitorWakeupNeed(mon, payload?.workflow_runs || [], nowMs);
      if (!verdict.shouldDispatch) {
        checked.push({ id: mon.id, repo: mon.repo, workflow: mon.workflow, dispatched: false, ageHours: verdict.ageHours, activeRuns: verdict.activeRuns, reason: verdict.reason });
        continue;
      }
      const dispRes = await ghFetchFn(env, `/repos/${org}/${mon.repo}/actions/workflows/${mon.workflow}/dispatches`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ref: mon.ref || "main" }),
      });
      const ok = dispRes.status === 204 || dispRes.ok;
      if (ok) {
        ring.set(key, nowMs);
        dispatched.push(mon.id);
      }
      checked.push({ id: mon.id, repo: mon.repo, workflow: mon.workflow, dispatched: ok, ageHours: verdict.ageHours, thresholdHours: verdict.thresholdHours, httpStatus: dispRes.status, reason: verdict.reason });
    } catch (err) {
      checked.push({ id: mon.id, repo: mon.repo, workflow: mon.workflow, dispatched: false, reason: String(err?.message || err).slice(0, 120) });
    }
  }

  return { ok: true, checkedCount: checked.length, dispatchedIds: dispatched, monitors: checked };
}
