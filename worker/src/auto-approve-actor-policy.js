/**
 * AUTON-03 + AUTON-06 Actor & 5-Gate Staging Auto-Approval Policy (<= 130 LOC, Cloudflare Edge ESM).
 */
import { evaluateAutoApproveCheckRuns, isNewerCheckRun } from "./auto-approve-check-gate.js";
import { evaluateAutonomyGuard } from "./autonomy-identity-guard.js";
import { findUnansweredHumanComments } from "./unanswered-comments.js";

export const BOT_1001_USER_ID = 372631589;
export const BOT_1001_LOGIN = "metarang-bot-1001[bot]";
export const GOVERNANCE_APP_LOGIN = "world-of-metarang-governance-app[bot]";

const INFRA_LOCK_PATH_RE = /^(?:\.github\/|(?:.*\/)?CODEOWNERS$)/i;
const BUGFIX_PR_TITLE_RE = /^(?:fix|hotfix|security)(?:\([^)]+\))?!?:/i;

export function isVerifiedBot1001User(user) {
  return (
    Number(user?.id) === BOT_1001_USER_ID &&
    String(user?.type || "") === "Bot" &&
    String(user?.login || "").toLowerCase() === BOT_1001_LOGIN
  );
}

export function findRegistryRepoEntry(registryPayload, repoSlug) {
  const clean = String(repoSlug || "").trim().split("/").pop().toLowerCase();
  if (!clean) return null;
  const list = registryPayload?.repositories || registryPayload?.repos || [];
  return (Array.isArray(list) ? list : []).find((r) => String(r?.name || r?.repo_slug || "").trim().toLowerCase() === clean) || null;
}

export function hasExistingGovernanceAppApproval(reviews = [], headSha = "") {
  if (!headSha || !Array.isArray(reviews)) return null;
  let latest = null;
  for (const rev of reviews) {
    if (String(rev?.user?.login || "").trim().toLowerCase() !== GOVERNANCE_APP_LOGIN) continue;
    const st = String(rev?.state || "").toUpperCase();
    if (st === "APPROVED" || st === "DISMISSED" || st === "CHANGES_REQUESTED") latest = rev;
  }
  return latest && String(latest.state || "").toUpperCase() === "APPROVED" && String(latest.commit_id || "") === headSha ? latest : null;
}

export function evaluateFiveGateAutoApproveCheckRuns(checkRuns) {
  const base = evaluateAutoApproveCheckRuns(checkRuns);
  let arb = null;
  for (const r of base.latestRuns || []) {
    if (String(r?.name || "").includes("governance-arbitration-quorum") && (!arb || isNewerCheckRun(r, arb))) arb = r;
  }
  const arbOk = Boolean(arb) && String(arb.status || "").toLowerCase() === "completed" && String(arb.conclusion || "").toLowerCase() === "success";
  const missingArb = { gate: "arbitration-gate", status: arb?.status || "missing", conclusion: arb?.conclusion || null };
  if (!base.eligible) {
    if (!arbOk && base.payload?.error === "GATES_NOT_ALL_GREEN" && Array.isArray(base.payload.missing_or_failed)) {
      base.payload.missing_or_failed.push(missingArb);
    }
    return base;
  }
  if (!arbOk) {
    return {
      eligible: false, statusCode: 412, latestRuns: base.latestRuns, verified: base.verified,
      payload: { ok: false, error: "GATES_NOT_ALL_GREEN", missing_or_failed: [missingArb], other_failures: [], pending_checks: [] },
    };
  }
  return { ...base, verified: [...base.verified, { gate: "arbitration-gate", name: arb.name, id: arb.id, url: arb.html_url }] };
}

export function evaluateAutoApproveActorPolicy({
  pr, repoSlug, repoEntry, reviews = [], issueComments = [], reviewComments = [], changedFiles = [], linkedIssue = null, rosterVerifiedLogins = null,
} = {}) {
  const loginLow = String(pr?.user?.login || "").toLowerCase();
  if (loginLow === "hosseinqadiri") return { allowed: true, actorKind: "owner" };
  if (!isVerifiedBot1001User(pr?.user)) {
    const spoof = loginLow.includes("metarang-bot-1001") || /\bBOT-1001\b/i.test(String(pr?.body || ""));
    return { allowed: false, statusCode: 403, reasonCode: spoof ? "AUTON_01_BOT_IDENTITY_SPOOF" : "FORBIDDEN_NON_OWNER_PR" };
  }
  if (pr?.draft === true || String(pr?.state || "open").toLowerCase() !== "open") {
    return { allowed: false, statusCode: 403, reasonCode: pr?.draft === true ? "AUTON_03_DRAFT_PR_DISALLOWED" : "PR_NOT_OPEN" };
  }
  const cleanRepo = String(repoSlug || "").trim().split("/").pop().toLowerCase();
  if (!repoEntry || typeof repoEntry !== "object") return { allowed: false, statusCode: 403, reasonCode: "AUTON_03_REPO_NOT_IN_REGISTRY" };
  if (cleanRepo === "ai-mcp-server" || repoEntry.auto_stage_a1_allowed === false || String(repoEntry.layer || "").toLowerCase() === "governance") {
    return { allowed: false, statusCode: 403, reasonCode: "AUTON_03_CONTROL_PLANE_STAGE_LOCKED" };
  }
  if (repoEntry.dokploy_stage_enabled !== true) return { allowed: false, statusCode: 403, reasonCode: "AUTON_03_DOKPLOY_STAGE_DISABLED" };
  const expectedStage = String(repoEntry.stage_branch || "staging");
  const baseRef = String(pr?.base?.ref || "");
  if (baseRef !== expectedStage || baseRef === "main" || baseRef.toLowerCase() === "main") {
    return { allowed: false, statusCode: 403, reasonCode: "AUTON_03_TARGET_BRANCH_NOT_STAGING" };
  }
  const latestHumanReviews = new Map();
  for (const r of reviews || []) {
    const u = String(r?.user?.login || "").trim().toLowerCase();
    if (!u || u.endsWith("[bot]") || String(r?.user?.type || "") !== "User") continue;
    const st = String(r?.state || "").toUpperCase();
    if (st === "APPROVED" || st === "CHANGES_REQUESTED" || st === "DISMISSED") latestHumanReviews.set(u, st);
  }
  if ([...latestHumanReviews.values()].includes("CHANGES_REQUESTED")) {
    return { allowed: false, statusCode: 403, reasonCode: "AUTON_06_HUMAN_CHANGES_REQUESTED" };
  }
  for (const f of changedFiles || []) {
    if (INFRA_LOCK_PATH_RE.test(String(f?.filename || f || "").replace(/\\/g, "/"))) {
      return { allowed: false, statusCode: 403, reasonCode: "AUTON_06_INFRA_LOCKED_PATH" };
    }
  }
  const humans = [...(rosterVerifiedLogins || [])];
  for (const c of [...(issueComments || []), ...(reviewComments || [])]) {
    const u = String(c?.user?.login || "").trim().toLowerCase();
    if (u && !u.endsWith("[bot]") && String(c?.user?.type || "") === "User") humans.push(u);
  }
  const auton = evaluateAutonomyGuard({
    repo: cleanRepo, prBody: pr?.body || "", prAuthor: pr.user.login, prAuthorType: pr.user.type, baseRef,
    headSha: pr?.head?.sha || "", files: changedFiles, prReviews: reviews, prComments: issueComments,
    prReviewComments: reviewComments, isBugfixPr: BUGFIX_PR_TITLE_RE.test(String(pr?.title || "")),
    linkedIssue, rosterVerifiedLogins: humans,
  });
  if (auton.veto || findUnansweredHumanComments(issueComments, reviewComments, humans).length > 0) {
    return { allowed: false, statusCode: 403, reasonCode: auton.ruleCodes.includes("AUTON-02") ? "AUTON_02_FORBIDDEN_SCOPE" : "AUTON_06_GUARD_VETO", findings: auton.findings };
  }
  return { allowed: true, actorKind: "bot-1001-staging" };
}
