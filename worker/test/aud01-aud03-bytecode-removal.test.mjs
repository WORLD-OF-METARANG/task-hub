import assert from "node:assert/strict";
import test from "node:test";
import { evaluateFiveVaultArbitration } from "../src/arbitration-council.js";

function buildCtx(files) {
  return {
    repo: "shared-contracts",
    prNumber: 99,
    prTitle: "fix(contracts): remove tracked python bytecode artifacts and harden contract locks",
    prBody: [
      "Task-UID: MR-FIX-SHARED-SEC-SC-04",
      "Citizen-ID: HM-2000001",
      "Closes WORLD-OF-METARANG/shared-contracts#12",
      "",
      "Blast radius & cross-repo parity with shared-sdk and blockchain-abi preserved.",
    ].join("\n"),
    prAuthor: "hosseinqadiri",
    prAuthorType: "User",
    prHeadRef: "fix/remove-bytecode",
    prBaseRef: "main",
    headSha: "1234567890abcdef1234567890abcdef12345678",
    dokployStageEnabled: false,
    files,
  };
}

test("AUD-01 & AUD-03 allow git rm cleanup of tracked .pyc/.pyo/__pycache__ artifacts", () => {
  const res = evaluateFiveVaultArbitration(
    buildCtx([
      { filename: "scripts/__pycache__/validate_contracts.cpython-314.pyc", status: "removed", additions: 0, deletions: 0, patch: "" },
      { filename: "tests/__pycache__/test_contracts_gate.cpython-314.pyc", status: "removed", additions: 0, deletions: 0, patch: "" },
      { filename: ".gitignore", status: "added", additions: 5, deletions: 0, patch: "+__pycache__/\n+*.py[cod]\n" },
      { filename: "tests/test_contracts_gate.py", status: "modified", additions: 12, deletions: 0, patch: "+assert True\n" },
    ])
  );
  assert.equal(res.verdict, "APPROVE");
  assert.equal(res.vetoCount, 0);
});

test("AUD-03 still vetoes added/modified bytecode and removed bytecode under tests/ never satisfies AUD-04", () => {
  const added = evaluateFiveVaultArbitration(
    buildCtx([
      { filename: "scripts/__pycache__/validate_contracts.cpython-314.pyc", status: "added", additions: 0, deletions: 0, patch: "" },
      { filename: "tests/test_contracts_gate.py", status: "modified", additions: 3, deletions: 0, patch: "+assert True\n" },
    ])
  );
  assert.equal(added.verdict, "VETO");
  const auditVote = added.votes.find((v) => v.arbiter === "arbiter:audit-engine");
  assert.ok(auditVote.ruleCodes.includes("AUD-03"));

  const missingRealTest = evaluateFiveVaultArbitration(
    buildCtx([
      { filename: "scripts/validate_contracts.py", status: "modified", additions: 2, deletions: 0, patch: "+x = 1\n" },
      { filename: "tests/__pycache__/test_contracts_gate.cpython-314.pyc", status: "removed", additions: 0, deletions: 0, patch: "" },
    ])
  );
  assert.equal(missingRealTest.verdict, "VETO");
  const auditVote2 = missingRealTest.votes.find((v) => v.arbiter === "arbiter:audit-engine");
  assert.ok(auditVote2.ruleCodes.includes("AUD-04"));
});

test("AUD-01 still vetoes deletion of real test files", () => {
  const deletedReal = evaluateFiveVaultArbitration(
    buildCtx([{ filename: "tests/test_contracts_gate.py", status: "removed", additions: 0, deletions: 19, patch: "" }])
  );
  assert.equal(deletedReal.verdict, "VETO");
  const auditVote = deletedReal.votes.find((v) => v.arbiter === "arbiter:audit-engine");
  assert.ok(auditVote.ruleCodes.includes("AUD-01"));
});
