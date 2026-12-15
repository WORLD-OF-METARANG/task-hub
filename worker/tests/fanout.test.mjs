import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  normalizeRepoSlug,
  resolveFanoutTargets,
  computeProgressRatio,
  buildMirroredSubIssueBody,
} from "../src/fanout-utils.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HUB_ROOT = path.resolve(__dirname, "../..");

describe("WORLD-OF-METARANG Task Hub 39-Repo Sub-Issue Fan-Out Engine", () => {
  const registry = JSON.parse(
    fs.readFileSync(path.join(HUB_ROOT, "schema/repo-registry.json"), "utf8")
  );

  it("normalizes org-prefixed slugs, backticks, URLs, and NONE sentinel cleanly", () => {
    assert.equal(normalizeRepoSlug("WORLD-OF-METARANG/ci-actions"), "ci-actions");
    assert.equal(normalizeRepoSlug("`WORLD-OF-METARANG/security-http3-api`"), "security-http3-api");
    assert.equal(normalizeRepoSlug("NONE"), "");
    assert.equal(normalizeRepoSlug("all-39-repos"), "ALL-39-REPOS");
  });

  it("resolves SPLIT_PER_REPO and ALL-39-REPOS targets excluding task-hub master container", () => {
    const dual = resolveFanoutTargets({
      targetRepo: "WORLD-OF-METARANG/github-bale-router",
      sharedRepos: "WORLD-OF-METARANG/task-hub, NONE",
      fanoutMode: "SPLIT_PER_REPO",
      hubRepo: "task-hub",
      repoRegistry: registry,
    });
    assert.deepEqual(dual, ["github-bale-router"]);

    const all38Peers = resolveFanoutTargets({
      targetRepo: "WORLD-OF-METARANG/task-hub",
      sharedRepos: "ALL-39-REPOS",
      fanoutMode: "SPLIT_PER_REPO",
      hubRepo: "task-hub",
      repoRegistry: registry,
    });
    assert.equal(all38Peers.length, 38);
    assert.ok(!all38Peers.includes("task-hub"));
    assert.ok(all38Peers.includes("code-graph"));
    assert.ok(all38Peers.includes("github-bale-router"));
  });

  it("builds structured METARANG-HUB-META sub-issue body and proportional base_score", () => {
    const body = buildMirroredSubIssueBody({
      hubRepo: "task-hub",
      orgName: "WORLD-OF-METARANG",
      hubIssue: {
        number: 20,
        html_url: "https://github.com/WORLD-OF-METARANG/task-hub/issues/20",
        body: "<!-- METARANG-HUB-META {\"task_uid\":\"MR-INFRA-04-WORKER\"} -->\n### الزامات\nتست توزیع",
      },
      parentMeta: {
        task_uid: "MR-INFRA-04-WORKER",
        epic_uid: "EP-INFRA-00",
        target_repo: "github-bale-router",
        shared_repos: "task-hub",
        tier: "L4-architect",
        base_score: 1900,
      },
      repoSlug: "github-bale-router",
      peerList: ["github-bale-router"],
      fanoutMode: "SPLIT_PER_REPO",
    });

    assert.ok(body.includes('"task_uid":"MR-INFRA-04-WORKER"'));
    assert.ok(body.includes('"parent_hub_issue":20'));
    assert.ok(body.includes('"base_score":950'));
    assert.equal(computeProgressRatio(0, 2), "0/2");
  });
});
