import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { evaluateFiveVaultArbitration } from "../src/arbitration-council.js";

function baseCtx(files) {
  return {
    repo: "task-hub",
    prNumber: 250,
    prTitle: "feat(sheets): modularize declarative sheets sync",
    prBody: "Task-UID: MR-PATH1-STEP3-ZERO-HARDCODE-10TAB-SHEETS-AND-ABOUT-SCHEMA\nRefs WORLD-OF-METARANG/task-hub#152",
    prAuthor: "hosseinqadiri",
    headSha: "1234567890abcdef1234567890abcdef12345678",
    files,
  };
}

describe("Worker Arbitration Council — AE-MOD-01..04 Enforcement", () => {
  it("vetoes oversized .gs module under AE-MOD-01", () => {
    const patch = Array.from({ length: 145 }, (_, i) => `+const x${i} = ${i};`).join("\n");
    const res = evaluateFiveVaultArbitration(baseCtx([
      { filename: "scripts/sheets-modules/00_Big.gs", status: "added", additions: 145, patch },
      { filename: "worker/test/sheets-modules-simulator.test.mjs", status: "added", additions: 5, patch: "+// sim" },
    ]));
    assert.equal(res.verdict, "VETO");
    const audit = res.votes.find((v) => v.arbiter === "arbiter:audit-engine");
    assert.ok(audit.ruleCodes.includes("AE-MOD-01"));
  });

  it("vetoes hardcoded repo counts and sheet header maps under AE-HC-02", () => {
    const res = evaluateFiveVaultArbitration(baseCtx([
      { filename: "scripts/sheets-modules/03_Exec.gs", status: "modified", additions: 2, patch: '+const TOTAL_REPOS = 41;\n+const REPO_HEADERS = ["a"];' },
      { filename: "worker/test/sheets-modules-simulator.test.mjs", status: "modified", additions: 2, patch: "+// sim" },
    ]));
    assert.equal(res.verdict, "VETO");
    const audit = res.votes.find((v) => v.arbiter === "arbiter:audit-engine");
    assert.ok(audit.ruleCodes.includes("AE-HC-02"));
  });

  it("vetoes monolithic multi-tab .gs under AE-ISO-03 and missing simulator under AE-SIM-04", () => {
    const res = evaluateFiveVaultArbitration(baseCtx([
      {
        filename: "scripts/sheets-modules/03_Mono.gs",
        status: "modified",
        additions: 3,
        patch: "+function syncOne() {}\n+function syncTwo() {}\n+function syncThree() {}",
      },
    ]));
    assert.equal(res.verdict, "VETO");
    const audit = res.votes.find((v) => v.arbiter === "arbiter:audit-engine");
    assert.ok(audit.ruleCodes.includes("AE-ISO-03"));
    assert.ok(audit.ruleCodes.includes("AE-SIM-04"));
  });
});
