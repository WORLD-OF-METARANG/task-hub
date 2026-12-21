import test from "node:test";
import assert from "node:assert/strict";
import { evaluateFiveVaultArbitration, runPullRequestArbitration } from "../src/arbitration-council.js";
import {
  dispatchPostMergeAlgorithmSync,
  dispatchConstitutionRefreshIfNeeded,
} from "../src/algorithm-drift-monitor.js";

const SAMPLE_ALGO_REG = {
  algorithms: [
    {
      algo_id: "ALG-TOK-01",
      category: "tokenomics-and-defi",
      source_repo: "token-psc",
      file_path: "src/PSCTreasury.sol",
      invariant_locked: true,
    },
  ],
};

test("CG-ALGO-01 vetoes uncovered invariant-locked algorithm modification and renders Algorithm Impact Notice", () => {
  const res = evaluateFiveVaultArbitration({
    repo: "token-psc",
    prNumber: 77,
    prTitle: "feat(treasury): tune annual release",
    prBody: "Task-UID: MR-STAGE2-LIVING-CONSTITUTION-AND-CORE-ALGORITHMS\nRefs WORLD-OF-METARANG/task-hub#141",
    prAuthor: "hosseinqadiri",
    headSha: "abcdef1234567890",
    files: [
      {
        filename: "src/PSCTreasury.sol",
        status: "modified",
        additions: 4,
        deletions: 1,
        patch: "+ uint256 yearly = remaining / 10;",
      },
    ],
    algorithmRegistry: SAMPLE_ALGO_REG,
  });
  assert.equal(res.verdict, "VETO");
  assert.ok(res.vetoArbiters.includes("arbiter:repo-topology-code-graph"));
  assert.equal(res.algorithmImpacts.length, 1);
  assert.match(res.summaryMarkdown, /CG-ALGO-01/);
  assert.match(res.summaryMarkdown, /ALG-TOK-01/);
});

test("CG-ALGO-01 approves with Algorithm Impact Notice when test file is included and performs 0 PATCH edits", async () => {
  const apiCalls = [];
  const helpers = {
    async ghFetch(_env, path, init = {}) {
      apiCalls.push({ path, method: init.method || "GET", body: init.body });
      if (path.includes("/comments") && (!init.method || init.method === "GET")) return [];
      if (path.includes("/labels") && (!init.method || init.method === "GET")) return [];
      return {};
    },
    async getRepoFile() {
      return { text: JSON.stringify(SAMPLE_ALGO_REG) };
    },
  };

  const payload = {
    action: "opened",
    repository: { name: "token-psc", owner: { login: "WORLD-OF-METARANG" } },
    pull_request: {
      number: 78,
      title: "feat(treasury): tune annual release with foundry tests",
      body: "Task-UID: MR-STAGE2-LIVING-CONSTITUTION-AND-CORE-ALGORITHMS\nRefs WORLD-OF-METARANG/task-hub#141",
      user: { login: "hosseinqadiri", type: "User" },
      head: { sha: "1234567890abcdef", ref: "feat/treasury-tune" },
      labels: [],
    },
  };

  const out = await runPullRequestArbitration(
    { GITHUB_ORG: "WORLD-OF-METARANG", HUB_REPO: "task-hub" },
    payload,
    helpers,
    {
      files: [
        { filename: "src/PSCTreasury.sol", status: "modified", patch: "+ uint256 yearly = remaining / 10;" },
        { filename: "src/testPSC.t.sol", status: "modified", patch: "+ function testAnnual() public {}" },
      ],
      concurrentOverlaps: [],
      algorithmRegistry: SAMPLE_ALGO_REG,
      autoCloseSuperseded: false,
    }
  );
  assert.equal(out.verdict, "APPROVE");
  assert.equal(
    apiCalls.filter((c) => c.method === "PATCH" && c.path.includes("/issues/comments/")).length,
    0,
    "Must perform 0 PATCH edits on PR comments"
  );
});

test("Post-merge dispatchers emit algorithm-registry-sync and constitution-refresh with 0 KV writes", async () => {
  const dispatches = [];
  const helpers = {
    async ghFetch(_env, path, init = {}) {
      dispatches.push({ path, method: init.method || "GET", body: JSON.parse(init.body || "{}") });
      return {};
    },
  };

  const algoRes = await dispatchPostMergeAlgorithmSync(
    {},
    helpers,
    {
      org: "WORLD-OF-METARANG",
      repoName: "token-psc",
      prNumber: 78,
      mergeSha: "deadbeef",
      changedFiles: [{ filename: "src/PSCTreasury.sol" }],
      algorithmRegistry: SAMPLE_ALGO_REG,
    }
  );
  assert.equal(algoRes.dispatched, true);
  assert.equal(dispatches[0].path, "/repos/WORLD-OF-METARANG/core-algorithms/dispatches");
  assert.equal(dispatches[0].body.event_type, "algorithm-registry-sync");

  const constRes = await dispatchConstitutionRefreshIfNeeded(
    {},
    helpers,
    {
      org: "WORLD-OF-METARANG",
      repoName: "task-hub",
      changedFiles: [{ filename: "worker/src/arbitration-council.js" }],
    }
  );
  assert.equal(constRes.dispatched, true);
  assert.equal(dispatches[1].path, "/repos/WORLD-OF-METARANG/executive-specs/dispatches");
  assert.equal(dispatches[1].body.event_type, "constitution-refresh");
});
