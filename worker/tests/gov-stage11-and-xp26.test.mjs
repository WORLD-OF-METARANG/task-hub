import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { CANONICAL_LABEL_COLORS } from "../src/taxonomy-labels.js";
import { evaluateFiveVaultArbitration } from "../src/arbitration-council.js";
import { buildXpAwardPayload, resolveDeveloperLevel } from "../src/xp-notify.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HUB_ROOT = path.resolve(__dirname, "../..");

describe("GOV-STAGE-11 & 26-Contributor XP Broadcast Card Fix", () => {
  const repoRegistry = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "schema/repo-registry.json"), "utf8"));
  const contributorsXpDoc = JSON.parse(fs.readFileSync(path.join(HUB_ROOT, "ledger/contributors-xp.json"), "utf8"));

  it("enables dokploy_stage_enabled and stage_branch='staging' on all 14 Dokploy runtime repositories", () => {
    const dokployRepos = repoRegistry.repositories.filter((r) => r.dokploy_stage_enabled === true);
    assert.equal(dokployRepos.length, 14);
    for (const r of dokployRepos) {
      assert.equal(r.stage_branch, "staging", `${r.name} must declare stage_branch='staging'`);
    }
  });

  it("registers GOV-STAGE-11 labels in CANONICAL_LABEL_COLORS", () => {
    assert.ok(CANONICAL_LABEL_COLORS["stage:staging-qa"]);
    assert.ok(CANONICAL_LABEL_COLORS["promotion:staging-to-main"]);
    assert.ok(CANONICAL_LABEL_COLORS["hotfix:emergency-main"]);
  });

  it("enforces TH-05, CI-05, AUD-05, and TH-04 official promotion protection in arbitration-council.js", () => {
    // 1. TH-05: runtime bugfix -> main blocked on dokploy_stage_enabled repo
    const th05Res = evaluateFiveVaultArbitration({
      repo: "core-microservices",
      prNumber: 901,
      prTitle: "fix(auth): update redirect handling",
      prBody: "- Task-UID: `MR-FIX-AUTH-99`\n- Refs WORLD-OF-METARANG/task-hub#145",
      prAuthor: "hosseinqadiri",
      prBaseRef: "main",
      prHeadRef: "fix/oauth-redirect",
      dokployStageEnabled: true,
      stageBranch: "staging",
      files: [
        { filename: "services/auth-service/internal/service/oauth_redirect.go", status: "modified", additions: 3, deletions: 1, patch: "+dest, err := url.Parse(destination)" },
        { filename: "services/auth-service/internal/service/oauth_redirect_test.go", status: "modified", additions: 8, deletions: 0, patch: "+func TestRedirect(t *testing.T) {}" },
      ],
    });
    assert.equal(th05Res.verdict, "VETO");
    const thVote = th05Res.votes.find((v) => v.arbiter === "arbiter:task-hub");
    assert.ok(thVote.ruleCodes.includes("TH-05"));

    // 2. CI-05: real LoginMenuModule cookie path + silent catch defect vetoed
    const ci05Res = evaluateFiveVaultArbitration({
      repo: "web-nextjs",
      prNumber: 902,
      prTitle: "fix(auth): sidebar login",
      prBody: "- Task-UID: `MR-FIX-WEB-99`\n- Refs WORLD-OF-METARANG/task-hub#145",
      prAuthor: "dev",
      prBaseRef: "staging",
      prHeadRef: "fix/login-cookie",
      dokployStageEnabled: true,
      stageBranch: "staging",
      files: [
        {
          filename: "src/components/shared/sidebar/LoginMenuModule.tsx",
          status: "modified",
          additions: 4,
          deletions: 0,
          patch: '+setCookie("auth", params);\n+try { fetchMe(); } catch (err) { /* silent */ }',
        },
        { filename: "tests/login.spec.ts", status: "modified", additions: 5, deletions: 0, patch: "+test('ok', () => {});" },
      ],
    });
    assert.equal(ci05Res.verdict, "VETO");
    const ciVote = ci05Res.votes.find((v) => v.arbiter === "arbiter:ci-actions");
    assert.ok(ciVote.ruleCodes.includes("CI-05"));

    // 3. TH-04 official promotion protection (staging -> main and promote/<UID> -> main never superseded)
    const th04Promo = evaluateFiveVaultArbitration({
      repo: "web-nextjs",
      prNumber: 905,
      prTitle: "fix(ci): harden metarang-core.yml (MR-FIX-WEB-CI-02)",
      prBody: "- Task-UID: `MR-FIX-WEB-CI-02`\n- Refs WORLD-OF-METARANG/task-hub#145",
      prAuthor: "hosseinqadiri",
      prBaseRef: "main",
      prHeadRef: "fix/ci-harden",
      dokployStageEnabled: true,
      stageBranch: "staging",
      files: [{ filename: ".github/workflows/metarang-core.yml", status: "modified", additions: 3, deletions: 0, patch: "+concurrency:" }],
      concurrentOverlaps: [
        {
          prNumber: 904,
          title: "Promote staging to main",
          headRef: "staging",
          baseRef: "main",
          labels: ["promotion:staging-to-main"],
          author: "hosseinqadiri",
          isBot: false,
          files: [".github/workflows/metarang-core.yml"],
        },
        {
          prNumber: 903,
          title: "chore(promote): promote MR-FIX-AUTH-01 to main",
          headRef: "promote/MR-FIX-AUTH-01",
          baseRef: "main",
          author: "hosseinqadiri",
          isBot: false,
          files: [".github/workflows/metarang-core.yml"],
        },
      ],
    });
    assert.equal(th04Promo.th04Lease.supersededPrs.length, 0);

    // 4. AUD-05: official promotion PR requires Stage CI + valid k6 evidence matching staging SHA
    const sha = "11223344556677889900aabbccddeeff00112233";
    const aud05Blocked = evaluateFiveVaultArbitration({
      repo: "sso-core",
      prNumber: 906,
      prTitle: "chore(promote): promote staging to main",
      prBody: "- Task-UID: `MR-FIX-SSO-02`\n- Refs WORLD-OF-METARANG/task-hub#145",
      prAuthor: "hosseinqadiri",
      prBaseRef: "main",
      prHeadRef: "promote/MR-FIX-SSO-02",
      headSha: sha,
      stageHeadSha: sha,
      stageCiVerified: false,
      dokployStageEnabled: true,
      stageBranch: "staging",
      files: [{ filename: "internal/application/auth.go", status: "modified", additions: 2, deletions: 1, patch: "+// stage verified" }],
    });
    assert.equal(aud05Blocked.verdict, "VETO");
    assert.ok(aud05Blocked.votes.find((v) => v.arbiter === "arbiter:audit-engine").ruleCodes.includes("AUD-05"));

    const ev = JSON.stringify({ thresholds_passed: true, unexpected_403: 0, unexpected_5xx: 0, staging_sha: sha, workflow_run_id: 510900001 });
    const aud05Ok = evaluateFiveVaultArbitration({
      repo: "sso-core",
      prNumber: 906,
      prTitle: "chore(promote): promote staging to main",
      prBody: "- Task-UID: `MR-FIX-SSO-02`\n- Refs WORLD-OF-METARANG/task-hub#145",
      prAuthor: "hosseinqadiri",
      prBaseRef: "main",
      prHeadRef: "promote/MR-FIX-SSO-02",
      headSha: sha,
      stageHeadSha: sha,
      stageCiVerified: true,
      prComments: [{ author: "github-actions[bot]", body: `<!-- METARANG-STAGE-K6-EVIDENCE ${ev} -->` }],
      dokployStageEnabled: true,
      stageBranch: "staging",
      files: [{ filename: "internal/application/auth.go", status: "modified", additions: 2, deletions: 1, patch: "+// stage verified" }],
    });
    assert.equal(aud05Ok.verdict, "APPROVE");
  });

  it("produces accurate 26-contributor Net XP & L7_Sovereign_Multiverse_Architect payload from ledger/contributors-xp.json", () => {
    assert.equal(contributorsXpDoc.total_contributors, 26);
    const payload = buildXpAwardPayload({
      repoSlug: "task-hub",
      taskUid: "MR-PATH1-STEP1-KV-SHIELD-AND-GOV-STAGE11",
      activityTitle: "GOV-STAGE-11 & 26-Contributor XP Broadcast Fix",
      xpAwarded: 1500,
      baseScore: 1500,
      qExec: 1.25,
      githubLogin: "hosseinqadiri",
      citizenId: "HM-2000001",
      scienceBranch: "governance-task-ledger",
      prOrIssueUrl: "https://github.com/WORLD-OF-METARANG/task-hub/pull/150",
      eventKind: "pr",
      eventNumber: 150,
      completions: [],
      contributorsXpDoc,
    });
    assert.equal(payload.total_contributors, 26);
    const expectedEntry = contributorsXpDoc.contributors.find((c) => c.citizen_id === "HM-2000001");
    assert.ok(expectedEntry, "HM-2000001 must exist in contributors-xp.json");
    assert.equal(payload.leaderboard_rank, expectedEntry.rank);
    assert.equal(payload.tier_slug, "L7_Sovereign_Multiverse_Architect");
    assert.equal(payload.developer_level, "🔱 Sovereign Multiverse Architect / معمار حاکم متاورس");
    assert.ok(payload.total_xp >= 150000, `Expected Option A recalibrated unified Net XP >= 150000, got ${payload.total_xp}`);
    assert.equal(payload.xp_to_next_level, 0);
    assert.equal(payload.progress_ratio, 1);

    // Graceful fallback when contributorsXpDoc is absent
    const fallback = buildXpAwardPayload({
      repoSlug: "task-hub",
      taskUid: "MR-TEST-FALLBACK",
      activityTitle: "Fallback Test",
      xpAwarded: 500,
      baseScore: 500,
      qExec: 1.0,
      githubLogin: "newdev",
      citizenId: "HM-9999999",
      scienceBranch: "devops-cybersecurity",
      completions: [{ citizen_id: "HM-9999999", final_score: 500, science_branch: "devops-cybersecurity" }],
      contributorsXpDoc: null,
    });
    assert.equal(fallback.total_contributors, 1);
    assert.equal(fallback.total_xp, 500);
    assert.equal(fallback.tier_slug, "L1_Pioneer");

    // Negative XP remediation tier check
    const neg = resolveDeveloperLevel(-250);
    assert.equal(neg.tier_slug, "Remediation_Required");
  });

  it("includes concurrency, arbitration-gate, and staging_qa_deferred in worker/src/index.js", () => {
    const src = fs.readFileSync(path.join(HUB_ROOT, "worker/src/index.js"), "utf8");
    assert.ok(src.includes("cancel-in-progress:"));
    assert.ok(src.includes("reusable-arbitration-gate.yml@v2"));
    assert.ok(src.includes("staging_qa_deferred"));
    assert.ok(src.includes("stage:staging-qa"));
    assert.ok(src.includes("ledger/contributors-xp.json"));
  });
});
