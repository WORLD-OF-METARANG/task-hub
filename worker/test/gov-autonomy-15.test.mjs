import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { evaluateAutonomyGuard } from "../src/autonomy-identity-guard.js";
import { computeAutonomyXpSplit, applySettlementToTreasury } from "../src/autonomy-xp-settlement.js";
import { computeMirroredRcaPenalty, evaluateDomainQuarantine, buildAutonomyQuarantineAlert } from "../src/autonomy-quarantine.js";
import { enforceInfraCutoverLockOnClose, isInfraLockedIssue } from "../src/infra-cutover-lock.js";
import { applyRemediationToAccountabilityLog } from "../src/self-remediation.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SRC_DIR = path.resolve(__dirname, "../src");

test("AE-MOD-01: all new autonomy worker modules stay <= 140 LOC", () => {
  for (const name of [
    "autonomy-identity-guard.js",
    "autonomy-xp-settlement.js",
    "autonomy-quarantine.js",
    "infra-cutover-lock.js",
  ]) {
    const lines = fs.readFileSync(path.join(SRC_DIR, name), "utf8").split("\n").length;
    assert.ok(lines <= 140, `${name} exceeds 140 LOC (${lines})`);
  }
});

test("AUTON-01..03 & AUTON-06: identity spoof, forbidden scope, main lock, unanswered human comment, infra lock", () => {
  const spoof = evaluateAutonomyGuard({
    repo: "web-nextjs",
    prAuthor: "fake-user",
    prAuthorType: "User",
    prBody: "Citizen-ID: BOT-1001",
    baseRef: "staging",
  });
  assert.equal(spoof.veto, true);
  assert.ok(spoof.ruleCodes.includes("AUTON-01"));

  const unanswered = evaluateAutonomyGuard({
    repo: "web-nextjs",
    prAuthor: "metarang-bot-1001[bot]",
    prAuthorType: "Bot",
    prBody: "Citizen-ID: BOT-1001\nCloses WORLD-OF-METARANG/task-hub#186",
    baseRef: "staging",
    isBugfixPr: true,
    linkedIssue: { number: 186, body: "<!-- METARANG-INFRA-LOCK -->", labels: ["infra:architect-lock"], comments: [] },
    rosterVerifiedLogins: ["theAwmin"],
    prComments: [{ id: 7991670149, user: { login: "theAwmin", type: "User" }, body: "Categorize URLs", created_at: "2026-12-23T11:58:38Z" }],
  });
  assert.equal(unanswered.veto, true);
  assert.ok(unanswered.findings.some((f) => f.includes("UNANSWERED_HUMAN_REVIEW_COMMENT")));
  assert.ok(unanswered.findings.some((f) => f.includes("INFRA_LOCK_REFS_ONLY")));
  assert.ok(unanswered.findings.some((f) => f.includes("RCA_DOSSIER_REQUIRED_BEFORE_PR")));
});

test("AUTON-04: zero-inflation 64%/36% XP split excludes issue reporter from co-author disqualification", () => {
  const split = computeAutonomyXpSplit({
    totalXp: 250,
    approvingHumanLogin: "theAwmin",
    approvingHumanCitizenId: "HM-2000007",
    prCoAuthors: ["theAwmin"],
    issueReporterLogin: "theAwmin",
  });
  assert.equal(split.ok, true);
  assert.equal(split.bot_xp, 160);
  assert.equal(split.human_supervisor_xp, 90);
  assert.equal(split.duplicate_supervisor_bonus_xp, 0);
  assert.equal(split.drift, 0);

  const treasury = applySettlementToTreasury({ treasury_xp_balance: 0, total_credited_xp: 0, total_human_supervisor_xp_awarded: 0, settlements: [] }, split, {
    taskUid: "MR-TEST-01",
    repo: "web-nextjs",
    prNumber: 265,
  });
  assert.equal(treasury.treasury_xp_balance, 160);
  assert.equal(treasury.total_human_supervisor_xp_awarded, 90);
});

test("AUTON-05: mirrored 64%/36% penalty, 60m quarantine, >=2 in 7d -> HALTED_ARCHITECT_REVIEW", () => {
  const pen = computeMirroredRcaPenalty({ penaltyXp: 100, approvingHumanLogin: "theAwmin", approvingHumanCitizenId: "HM-2000007" });
  assert.equal(pen.bot_debit_xp, -64);
  assert.equal(pen.human_debit_xp, -36);
  assert.equal(pen.drift, 0);

  const q1 = evaluateDomainQuarantine({ fault_history_7d: [], quarantined_domains: {} }, { domain: "frontend", repo: "web-nextjs", incidentId: "INC-1", nowIso: "2026-12-23T12:00:00Z" });
  assert.equal(q1.halted, false);
  const q2 = evaluateDomainQuarantine(q1.profile, { domain: "frontend", repo: "web-nextjs", incidentId: "INC-2", nowIso: "2026-12-23T13:00:00Z" });
  assert.equal(q2.halted, true);
  assert.equal(q2.profile.status, "HALTED_ARCHITECT_REVIEW");

  const alert = buildAutonomyQuarantineAlert({ repo: "web-nextjs", domain: "frontend", incidentId: "INC-2", penalty: pen, quarantine: q2 });
  assert.equal(alert.tag, "[AUTONOMY-QUARANTINE]");
  assert.ok(alert.bale_channels.includes("5598386950"));
});

test("AUTON-06 Part 3: infra-cutover-lock reopens prematurely closed issue and notifies Bale", async () => {
  const calls = [];
  const baleCalls = [];
  const issue = { number: 186, labels: [{ name: "infra:architect-lock" }], body: "- [ ] Cutover DNS\n<!-- METARANG-INFRA-LOCK -->" };
  assert.equal(isInfraLockedIssue(issue), true);
  const res = await enforceInfraCutoverLockOnClose({
    repo: "task-hub",
    issue,
    comments: [],
    ghFetch: async (url, init) => { calls.push({ url, method: init?.method }); return {}; },
    notifyBale: async (msg) => { baleCalls.push(msg); },
  });
  assert.equal(res.reopened, true);
  assert.equal(calls.length, 2);
  assert.equal(baleCalls.length, 1);

  const doneIssue = { number: 186, labels: [{ name: "infra:architect-lock" }], body: "- [x] Cutover DNS\n<!-- METARANG-INFRA-LOCK -->" };
  const unlocked = await enforceInfraCutoverLockOnClose({
    repo: "task-hub",
    issue: doneIssue,
    comments: [{ user: { login: "hosseinqadiri" }, body: "[ARCHITECT-INFRA-COMPLETED: HM-2000001]" }],
    ghFetch: async () => { throw new Error("should not reopen"); },
  });
  assert.equal(unlocked.reopened, false);
});

test("self-remediation promotion PR credits responsible author in commitAuthors", () => {
  const doc = {
    records: [{
      incident_id: "INC-PROMO-1",
      task_uid: "MR-PROMO-1",
      pilot_repo: "web-nextjs",
      responsible_author: { github_login: "theAwmin" },
      base_escalated_penalty_xp: -100,
      self_remediation_forgiveness_pct: 75,
      remediation_status: "OPEN",
    }],
  };
  const res = applyRemediationToAccountabilityLog({
    accountabilityDoc: doc,
    dispatchStateDoc: {},
    taskUids: ["MR-PROMO-1"],
    targetRepo: "web-nextjs",
    prAuthorLogin: "metarang-bot-1001[bot]",
    commitAuthors: ["theAwmin"],
    hasRegressionTest: true,
    ciPassed: true,
  });
  assert.equal(res.selfRemediatedCount, 1);
  assert.equal(doc.records[0].effective_penalty_xp, -25);
});
