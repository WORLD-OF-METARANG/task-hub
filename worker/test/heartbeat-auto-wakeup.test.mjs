import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { describe, it } from "node:test";
import { fileURLToPath } from "node:url";

import {
  DEFAULT_CRITICAL_HEARTBEATS,
  evaluateMonitorWakeupNeed,
  runHeartbeatAutoWakeup,
} from "../src/heartbeat-auto-wakeup.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SRC_FILE = path.resolve(__dirname, "../src/heartbeat-auto-wakeup.js");

describe("HB-02 & Critical Heartbeat Edge Cron Auto-Wakeup", () => {
  it("enforces pure Edge compatibility (zero node:* imports, LF-only, <= 110 LOC)", () => {
    const raw = fs.readFileSync(SRC_FILE);
    assert.equal(raw.includes(13), false, "CRLF forbidden");
    const txt = raw.toString("utf8");
    assert.equal(txt.includes("node:"), false, "Zero node:* imports allowed in worker/src");
    assert.ok(txt.split("\n").length <= 111);
    const hb02 = DEFAULT_CRITICAL_HEARTBEATS.find((m) => m.id === "HB-02");
    assert.equal(hb02.workflow, "rca-comment-to-milestone.yml");
    assert.equal(hb02.wakeupThresholdHours, 2.0);
  });

  it("dispatches workflow_dispatch when HB-02 age >= 2.0h and 0 active/queued runs exist", async () => {
    const nowMs = Date.parse("2026-12-26T18:00:00Z");
    const calls = [];
    const mockGhFetch = async (_env, apiPath, opts = {}) => {
      calls.push({ apiPath, method: opts.method || "GET", body: opts.body || "" });
      if (apiPath.endsWith("/dispatches")) {
        return new Response(null, { status: 204 });
      }
      if (apiPath.includes("rca-comment-to-milestone.yml")) {
        return new Response(
          JSON.stringify({
            workflow_runs: [{ status: "completed", conclusion: "success", updated_at: "2026-12-26T15:50:00Z" }],
          }),
          { status: 200 }
        );
      }
      return new Response(
        JSON.stringify({
          workflow_runs: [{ status: "completed", conclusion: "success", updated_at: "2026-12-26T17:45:00Z" }],
        }),
        { status: 200 }
      );
    };

    const ring = new Map();
    const res1 = await runHeartbeatAutoWakeup({ GITHUB_ORG: "WORLD-OF-METARANG" }, mockGhFetch, {
      nowMs,
      cooldownMap: ring,
    });
    assert.equal(res1.ok, true);
    assert.deepEqual(res1.dispatchedIds, ["HB-02"]);
    const postCall = calls.find((c) => c.method === "POST");
    assert.ok(postCall.apiPath.includes("rca-comment-to-milestone.yml/dispatches"));
    assert.deepEqual(JSON.parse(postCall.body), { ref: "main" });

    // Cooldown prevents duplicate dispatch within 15-minute window
    const res2 = await runHeartbeatAutoWakeup({ GITHUB_ORG: "WORLD-OF-METARANG" }, mockGhFetch, {
      nowMs: nowMs + 60_000,
      cooldownMap: ring,
    });
    assert.deepEqual(res2.dispatchedIds, []);
  });

  it("skips dispatch when a run is queued or in_progress", () => {
    const nowMs = Date.parse("2026-12-26T18:00:00Z");
    const verdict = evaluateMonitorWakeupNeed(
      { id: "HB-02", wakeupThresholdHours: 2.0 },
      [
        { status: "queued", created_at: "2026-12-26T17:59:00Z" },
        { status: "completed", updated_at: "2026-12-26T14:00:00Z" },
      ],
      nowMs
    );
    assert.equal(verdict.shouldDispatch, false);
    assert.equal(verdict.activeRuns, 1);
    assert.equal(verdict.reason, "ACTIVE_OR_QUEUED_RUN_PRESENT");
  });
});
