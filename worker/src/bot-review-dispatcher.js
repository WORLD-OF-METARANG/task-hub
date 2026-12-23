/**
 * Option B Strict Tier-1 PR Review Auto-Responder Dispatcher (<= 140 LOC).
 */
import { computeTier1AuthorizedReviewers } from "./tier1-reviewers.js";
import { resolveResponderSurface } from "./bot-review-surfaces.js";

export const MAX_BOT_REPLIES_PER_PR_PER_HOUR = 3;
export const RATE_LIMIT_WINDOW_MS = 60 * 60 * 1000;
const ISOLATE_PR_REPLY_TIMESTAMPS = new Map();

export function parseCodeownersHandles(text = "") {
  const logins = new Set();
  const teamSlugs = new Set();
  for (const rawLine of String(text || "").split(/\r?\n/)) {
    const line = rawLine.replace(/#.*$/, "").trim();
    if (!line) continue;
    for (const tok of line.split(/\s+/).slice(1)) {
      if (!tok.startsWith("@")) continue;
      const body = tok.slice(1).trim();
      if (body.includes("/")) {
        const slug = body.split("/")[1]?.trim().toLowerCase();
        if (slug) teamSlugs.add(slug);
      } else if (body) logins.add(body.toLowerCase());
    }
  }
  return { logins: [...logins], teamSlugs: [...teamSlugs] };
}

export function extractPrCommentEvent(event, payload = {}) {
  const evt = String(event || "").trim().toLowerCase();
  const act = String(payload.action || "").trim().toLowerCase();
  const repoSlug = String(payload.repository?.name || "").trim();
  const org = payload.repository?.owner?.login || "WORLD-OF-METARANG";
  if (evt === "issue_comment" && act === "created" && payload.issue?.pull_request && payload.comment?.id) {
    return {
      repoSlug, prNumber: Number(payload.issue.number), commentId: String(payload.comment.id), commentType: "issue_comment",
      authorLogin: String(payload.comment.user?.login || "").trim(), authorType: String(payload.comment.user?.type || "").trim().toLowerCase(),
      body: String(payload.comment.body || "").trim(), reactionPath: `/repos/${org}/${repoSlug}/issues/comments/${payload.comment.id}/reactions`,
    };
  }
  if (evt === "pull_request_review" && act === "submitted" && payload.pull_request?.number && payload.review?.id) {
    return {
      repoSlug, prNumber: Number(payload.pull_request.number), commentId: String(payload.review.id), commentType: "pull_request_review",
      authorLogin: String(payload.review.user?.login || "").trim(), authorType: String(payload.review.user?.type || "").trim().toLowerCase(),
      body: String(payload.review.body || "").trim(), reactionPath: null,
    };
  }
  if (evt === "pull_request_review_comment" && act === "created" && payload.pull_request?.number && payload.comment?.id) {
    return {
      repoSlug, prNumber: Number(payload.pull_request.number), commentId: String(payload.comment.id), commentType: "pull_request_review_comment",
      authorLogin: String(payload.comment.user?.login || "").trim(), authorType: String(payload.comment.user?.type || "").trim().toLowerCase(),
      body: String(payload.comment.body || "").trim(), reactionPath: `/repos/${org}/${repoSlug}/pulls/comments/${payload.comment.id}/reactions`,
    };
  }
  return null;
}

export function evaluateOptionBTrigger(params = {}) {
  const { event, payload, rosterVerifiedLogins = [], codeownersLogins = [], domainTeamLogins = [], recentReplyMs = [], nowMs = Date.now() } = params;
  const info = extractPrCommentEvent(event, payload);
  if (!info || !info.repoSlug || !info.prNumber) return { allowed: false, reason: "not_pr_comment" };
  const loginLower = info.authorLogin.toLowerCase();
  if (!loginLower || info.authorType === "bot" || loginLower.endsWith("[bot]")) {
    return { allowed: false, reason: "bot_author", info };
  }
  const authorized = computeTier1AuthorizedReviewers(rosterVerifiedLogins, codeownersLogins, domainTeamLogins);
  if (!authorized.has(loginLower)) return { allowed: false, reason: "unauthorized_external_or_other_team", info };
  const recent = (recentReplyMs || []).filter((ts) => nowMs - ts < RATE_LIMIT_WINDOW_MS);
  if (recent.length >= MAX_BOT_REPLIES_PER_PR_PER_HOUR) {
    return { allowed: false, reason: "rate_limited_ping_pong", info, recentCount: recent.length };
  }
  return { allowed: true, reason: "authorized_tier1_specialist", info, recentCount: recent.length };
}

export async function dispatchBot1001PrResponder(env, payload, event, deps = {}) {
  if (String(env?.AUTONOMY_KILL_SWITCH || "false").trim().toLowerCase() === "true") {
    return { dispatched: false, reason: "kill_switch_active" };
  }
  const info = extractPrCommentEvent(event, payload);
  if (!info) return { dispatched: false, reason: "not_pr_comment" };
  const ghFetchFn = deps.ghFetch;
  const org = env?.GITHUB_ORG || "WORLD-OF-METARANG";
  const hubRepo = env?.HUB_REPO || "task-hub";
  const nowMs = typeof deps.nowMs === "number" ? deps.nowMs : Date.now();
  const rateStore = deps.rateStore || ISOLATE_PR_REPLY_TIMESTAMPS;
  const prKey = `${info.repoSlug}#${info.prNumber}`;
  const recentReplyMs = (rateStore.get(prKey) || []).filter((ts) => nowMs - ts < RATE_LIMIT_WINDOW_MS);

  let codeownersLogins = deps.codeownersLogins || [];
  let domainTeamLogins = deps.domainTeamLogins || [];
  if (ghFetchFn && codeownersLogins.length === 0 && domainTeamLogins.length === 0) {
    try {
      const coFile = await ghFetchFn(env, `/repos/${org}/${info.repoSlug}/contents/.github/CODEOWNERS`);
      const parsed = parseCodeownersHandles(atob(String(coFile?.content || "").replace(/\s+/g, "")));
      codeownersLogins = parsed.logins;
      const teams = await ghFetchFn(env, `/repos/${org}/${info.repoSlug}/teams?per_page=20`).catch(() => []);
      const slugs = new Set([...parsed.teamSlugs, ...(Array.isArray(teams) ? teams.map((t) => String(t?.slug || "").toLowerCase()).filter(Boolean) : [])]);
      const memberSet = new Set();
      for (const slug of slugs) {
        const members = await ghFetchFn(env, `/orgs/${org}/teams/${slug}/members?per_page=50`).catch(() => []);
        for (const m of Array.isArray(members) ? members : []) if (m?.login) memberSet.add(String(m.login).toLowerCase());
      }
      domainTeamLogins = [...memberSet];
    } catch (err) {
      console.warn("[bot-review-dispatcher] CODEOWNERS/team lookup failed; failing closed:", err?.message || String(err));
    }
  }
  const decision = evaluateOptionBTrigger({
    event, payload, rosterVerifiedLogins: deps.rosterVerifiedLogins || [], codeownersLogins, domainTeamLogins, recentReplyMs, nowMs,
  });
  if (!decision.allowed) return { dispatched: false, reason: decision.reason };
  if (ghFetchFn && info.reactionPath) {
    await ghFetchFn(env, info.reactionPath, { method: "POST", body: JSON.stringify({ content: "eyes" }) }).catch((err) => {
      console.warn("[bot-review-dispatcher] eyes reaction failed:", err?.message || String(err));
    });
  }
  const surface = await resolveResponderSurface(env, ghFetchFn, { org, repo: info.repoSlug, prNumber: info.prNumber, commentId: info.commentId });
  if (!surface) return { dispatched: false, reason: "task_uid_already_on_main_or_closed_pr" };
  if (ghFetchFn) {
    await ghFetchFn(env, `/repos/${org}/${hubRepo}/actions/workflows/bot-1001-pr-responder.yml/dispatches`, {
      method: "POST",
      body: JSON.stringify({
        ref: env?.HUB_BRANCH || "main",
        inputs: {
          target_repo: info.repoSlug, pr_number: String(info.prNumber),
          comment_id: info.commentId, comment_type: info.commentType, reviewer_login: info.authorLogin,
          surface: surface.surface, task_uid: surface.taskUid || "", target_ref: surface.targetRef || "",
        },
      }),
    });
  }
  rateStore.set(prKey, [...recentReplyMs, nowMs]);
  return { dispatched: true, surface: surface.surface, reason: decision.reason, target_repo: info.repoSlug, pr_number: info.prNumber, comment_id: info.commentId, reviewer_login: info.authorLogin };
}
