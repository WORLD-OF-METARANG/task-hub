/**
 * Stage-QA lifecycle linkage for BOT-1001 `staging -> main` Promotion PRs (<= 140 LOC).
 * Fail-closed when a linked staging PR has an unanswered Tier-1 comment, an open Stage-QA delta PR,
 * or lacks trusted METARANG-STAGE-K6-EVIDENCE (thresholds_passed: true) for the current staging HEAD.
 */
import { findUnansweredHumanComments } from "./unanswered-comments.js";

export const STAGE_QA_LABEL = "stage:staging-qa";
export const STAGE_QA_BRANCH_RE = /^fix\/.+-stage-qa-\d+$/i;
const K6_EVIDENCE_RE = /<!--\s*METARANG-STAGE-K6-EVIDENCE\s+(\{.*?\})\s*-->/gis;
const TRUSTED_EVIDENCE_AUTHORS = new Set(["github-actions[bot]", "world-of-metarang-governance-app[bot]"]);
const TASK_UID_RE = /Task-UID:?\*{0,2}:?\s*`?([A-Z0-9][A-Z0-9-]+)`?/i;

export const extractTaskUid = (body = "") => (String(body || "").match(TASK_UID_RE) || [])[1] || "";
const slugify = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
export const stageQaBranchName = (taskUid, commentId) => `fix/${slugify(taskUid)}-stage-qa-${commentId}`;
const labelNames = (pr) => (pr?.labels || []).map((l) => String(typeof l === "string" ? l : l?.name || "").toLowerCase());
export const isStageQaMergedPr = (pr, stageBranch = "staging") =>
  Boolean(pr?.merged_at || pr?.merged) && String(pr?.base?.ref || "") === stageBranch && labelNames(pr).includes(STAGE_QA_LABEL);

export function latestTrustedK6Evidence(prComments = [], headSha = "") {
  let found = null;
  const sorted = [...(prComments || [])].sort((a, b) => String(a.created_at || "").localeCompare(String(b.created_at || "")));
  for (const c of sorted) {
    const login = String(c?.user?.login || c?.author || "").toLowerCase();
    if (!TRUSTED_EVIDENCE_AUTHORS.has(login)) continue;
    for (const m of String(c.body || "").matchAll(K6_EVIDENCE_RE)) {
      try {
        const ev = JSON.parse(m[1]);
        const sha = String(ev.staging_sha || ev.head_sha || "");
        if (headSha && sha && (headSha.startsWith(sha.slice(0, 12)) || sha.startsWith(headSha.slice(0, 12)))) found = ev;
      } catch { /* malformed evidence is ignored (fail-closed) */ }
    }
  }
  return found;
}

export function evaluatePromotionLifecycle(ctx = {}) {
  const findings = [];
  if (ctx.linkFailed) findings.push("AUTON-06: PROMOTION_BLOCKED linked staging PR state is unverifiable (GitHub lookup failed; fail-closed).");
  const roster = ctx.rosterVerifiedLogins || [];
  for (const sp of ctx.linkedStagingPrs || []) {
    const unanswered = findUnansweredHumanComments(sp.comments, sp.reviewComments, roster, ctx.codeownersLogins, ctx.domainTeamLogins);
    if (unanswered.length > 0) {
      findings.push(`AUTON-06: PROMOTION_BLOCKED linked staging PR #${sp.number} has unanswered Tier-1 specialist comment(s) [${unanswered.map((u) => u.comment_id).join(", ")}].`);
    }
  }
  for (const d of ctx.openStageQaDeltaPrs || []) {
    findings.push(`AUTON-06: PROMOTION_BLOCKED open Stage-QA delta PR #${d.number} (\`${d.head_ref}\`) must merge into staging first.`);
  }
  const ev = latestTrustedK6Evidence(ctx.prComments, String(ctx.stagingHeadSha || ""));
  if (!ev || ev.thresholds_passed !== true) {
    findings.push(`AUTON-06: PROMOTION_BLOCKED missing trusted \`METARANG-STAGE-K6-EVIDENCE\` (\`thresholds_passed: true\`) for staging HEAD \`${String(ctx.stagingHeadSha || "").slice(0, 12) || "UNKNOWN"}\`.`);
  }
  return { veto: findings.length > 0, findings, k6Evidence: ev };
}

/** Throws on GitHub lookup failure so callers can fail closed. */
export async function fetchLinkedStagingContext(env, ghFetch, { org, repo, taskUid, stageBranch = "staging" }) {
  const base = `/repos/${org}/${repo}`;
  const merged = (await ghFetch(env, `${base}/pulls?state=closed&base=${stageBranch}&per_page=50`)) || [];
  const linkedStagingPrs = [];
  for (const pr of merged.filter((p) => isStageQaMergedPr(p, stageBranch) && extractTaskUid(p.body) === taskUid)) {
    const comments = await ghFetch(env, `${base}/issues/${pr.number}/comments?per_page=100`);
    const reviewComments = await ghFetch(env, `${base}/pulls/${pr.number}/comments?per_page=100`);
    linkedStagingPrs.push({ number: pr.number, comments, reviewComments });
  }
  const open = (await ghFetch(env, `${base}/pulls?state=open&base=${stageBranch}&per_page=50`)) || [];
  const openStageQaDeltaPrs = open.filter((p) => STAGE_QA_BRANCH_RE.test(String(p.head?.ref || "")) && String(p.head.ref).includes(slugify(taskUid))).map((p) => ({ number: p.number, head_ref: p.head.ref }));
  return { linkedStagingPrs, openStageQaDeltaPrs };
}
