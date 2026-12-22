import test from "node:test";
import assert from "node:assert/strict";
import {
  resolveTh04PriorityLease,
  isDependabotLeaseStaleOrFailing,
} from "../src/arbitration-council.js";

test("Step 4C: stale or failing dependabot[bot] PR does not hold indefinite TH-04 file lease", () => {
  const nowMs = Date.parse("2026-12-22T12:00:00Z");
  const newerDepPr = {
    prNumber: 66,
    title: "build(deps): bump vitest from 2.1.0 to 2.1.9",
    author: "dependabot[bot]",
    headRef: "dependabot/npm_and_yarn/vitest-2.1.9",
    baseRef: "main",
    isBot: true,
    isDependabot: true,
    updatedAt: "2026-12-22T11:30:00Z",
  };
  const zombieFailingDepPr = {
    prNumber: 37,
    title: "build(deps): bump mocha from 10.0.0 to 10.7.0",
    author: "dependabot[bot]",
    headRef: "dependabot/npm_and_yarn/mocha-10.7.0",
    baseRef: "main",
    isBot: true,
    isDependabot: true,
    ciFailing: true,
    updatedAt: "2026-12-22T10:00:00Z",
    files: ["package-lock.json"],
  };
  const zombieStaleDepPr = {
    prNumber: 38,
    title: "build(deps): bump eslint from 8.0.0 to 8.57.0",
    author: "dependabot[bot]",
    headRef: "dependabot/npm_and_yarn/eslint-8.57.0",
    baseRef: "main",
    isBot: true,
    isDependabot: true,
    ciFailing: false,
    updatedAt: "2026-12-01T10:00:00Z",
    files: ["package-lock.json"],
  };

  assert.equal(isDependabotLeaseStaleOrFailing(zombieFailingDepPr, nowMs), true);
  assert.equal(isDependabotLeaseStaleOrFailing(zombieStaleDepPr, nowMs), true);
  assert.equal(isDependabotLeaseStaleOrFailing(newerDepPr, nowMs), false);

  const lease = resolveTh04PriorityLease(newerDepPr, [zombieFailingDepPr, zombieStaleDepPr], "staging", nowMs);
  assert.equal(lease.status, "ISOLATED");
  assert.equal(lease.activeBlockers.length, 0);
  assert.equal(lease.releasedDependabotLeases.length, 2);
});

test("Step 4C: newer dependabot[bot] PR supersedes older dependabot[bot] PR for identical dependency scope", () => {
  const nowMs = Date.parse("2026-12-22T12:00:00Z");
  const newerDepPr = {
    prNumber: 65,
    title: "build(deps): bump lodash from 4.17.20 to 4.17.22",
    author: "dependabot[bot]",
    headRef: "dependabot/npm_and_yarn/lodash",
    baseRef: "main",
    isBot: true,
    isDependabot: true,
    updatedAt: "2026-12-22T11:30:00Z",
  };
  const olderDepPr = {
    prNumber: 40,
    title: "build(deps): bump lodash from 4.17.20 to 4.17.21",
    author: "dependabot[bot]",
    headRef: "dependabot/npm_and_yarn/lodash",
    baseRef: "main",
    isBot: true,
    isDependabot: true,
    updatedAt: "2026-12-22T11:00:00Z",
    files: ["package-lock.json"],
  };

  const lease = resolveTh04PriorityLease(newerDepPr, [olderDepPr], "staging", nowMs);
  assert.equal(lease.status, "ISOLATED");
  assert.equal(lease.supersededPrs.length, 1);
  assert.equal(lease.supersededPrs[0].prNumber, 40);
  assert.equal(lease.supersededPrs[0].reason, "SUPERSEDED_DEPENDABOT_PR");
});
