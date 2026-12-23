/**
 * GOV-AUTONOMY-15 (AUTON-01..03 & AUTON-06) Worker Guard (<= 140 LOC).
 */

export const BOT_1001_LOGIN = "metarang-bot-1001[bot]";
export const BOT_1001_CITIZEN_ID = "BOT-1001";
export const BOT_1001_APP_ID = 6357994;
export const ARCHITECT_LOGIN = "hosseinqadiri";
export const RCA_DOSSIER_MARKER = "<!-- METARANG-RCA-DOSSIER -->";
export const INFRA_LOCK_MARKER = "<!-- METARANG-INFRA-LOCK -->";
export const INFRA_LOCK_LABEL = "infra:architect-lock";

const BOT_1001_CLAIM_RE = /\*?\*?Citizen-ID:?\*?\*?:?\s*`?(BOT-1001)`?/i;
const BOT_REPLY_RE = /<!--\s*METARANG-BOT-REVIEW-REPLY:\s*(\d+)\s*-->/gi;
const RCA_DOSSIER_RE = /<!--\s*METARANG-RCA-DOSSIER(?::[^>]*)?\s*-->/i;
const CLOSES_REF_RE = /\b(?:Closes|Fixes|Resolves)\s+(?:WORLD-OF-METARANG\/)?([a-z0-9._-]+)?#(\d+)\b/gi;

const FORBIDDEN_SCOPES = [
  ["solidity_contract", /\.sol$/i],
  ["constitution_or_b2", /(?:^|\/)constitution\/(?:governance-constitution|ratified-domain-parameters|CONSTITUTION)/i],
  ["sso_signing_or_jwks", /(?:^|\/)(?:jwks|signing[-_]?keys?|jwt[-_]?keys?)|\.(?:pem|key|jwk)$/i],
  ["brand_geometry", /(?:^|\/)(?:brand[-_]?geometry|logo[-_]?geometry|00-design-system\/brand\/)/i],
];

export function isVerifiedBot1001(login, userType = "") {
  return String(login || "").trim().toLowerCase() === BOT_1001_LOGIN && String(userType || "").trim().toLowerCase() === "bot";
}
export function claimsBot1001Identity(prBody) {
  return BOT_1001_CLAIM_RE.test(String(prBody || ""));
}
export function computeTier1AuthorizedReviewers(verifiedHumans = null, codeowners = null, domainTeamLogins = null) {
  const norm = (xs) => new Set([...(xs || [])].map((u) => String(u || "").trim().toLowerCase()).filter(Boolean));
  const verified = norm(verifiedHumans);
  const owners = norm(codeowners);
  const team = norm(domainTeamLogins);
  const repoScoped = new Set([...owners, ...team]);
  if (repoScoped.size > 0) {
    const out = new Set([ARCHITECT_LOGIN, ...owners]);
    for (const u of repoScoped) if (verified.size === 0 || verified.has(u)) out.add(u);
    return out;
  }
  return verified.size > 0 ? new Set([ARCHITECT_LOGIN, ...verified]) : new Set([ARCHITECT_LOGIN]);
}
export function findUnansweredHumanComments(prComments = [], prReviewComments = [], allowedHumans = null, codeowners = null, domainTeamLogins = null) {
  const entries = [];
  for (const list of [prComments || [], prReviewComments || []]) {
    for (const item of list) {
      if (!item || typeof item !== "object" || item.id == null) continue;
      const login = String(item.user?.login || item.author || "").trim();
      const userType = String(item.user?.type || item.user_type || "").trim().toLowerCase();
      const body = String(item.body || "").trim();
      if (!login || !body) continue;
      entries.push({ id: Number(item.id), login, loginLower: login.toLowerCase(), userType, body, createdAt: String(item.created_at || "") });
    }
  }
  entries.sort((a, b) => (a.createdAt < b.createdAt ? -1 : a.createdAt > b.createdAt ? 1 : a.id - b.id));
  const replyPos = new Map();
  for (const e of entries) {
    if (e.loginLower !== BOT_1001_LOGIN) continue;
    for (const m of e.body.matchAll(BOT_REPLY_RE)) {
      replyPos.set(Number(m[1]), `${e.createdAt}#${String(e.id).padStart(16, "0")}`);
    }
  }
  const allowSet = computeTier1AuthorizedReviewers(allowedHumans, codeowners, domainTeamLogins);
  const unanswered = [];
  for (const e of entries) {
    if (e.userType === "bot" || e.loginLower.endsWith("[bot]") || !allowSet.has(e.loginLower)) continue;
    const myPos = `${e.createdAt}#${String(e.id).padStart(16, "0")}`;
    const rPos = replyPos.get(e.id);
    if (!rPos || rPos <= myPos) unanswered.push({ comment_id: e.id, author: e.login, created_at: e.createdAt });
  }
  return unanswered;
}

export function evaluateAutonomyGuard(ctx = {}) {
  const repo = String(ctx.repo || "").trim().toLowerCase();
  const prBody = String(ctx.prBody || ctx.pr_body || "");
  const prAuthor = String(ctx.prAuthor || ctx.pr_author || "");
  const prAuthorType = String(ctx.prAuthorType || ctx.pr_author_type || "");
  const baseRef = String(ctx.baseRef || ctx.pr_base_ref || "main").trim().toLowerCase();
  const headSha = String(ctx.headSha || ctx.pr_head_sha || "");
  const verifiedBot = isVerifiedBot1001(prAuthor, prAuthorType);
  const claimedBot = claimsBot1001Identity(prBody);
  const ruleCodes = [];
  const findings = [];
  if (claimedBot && !verifiedBot) {
    ruleCodes.push("AUTON-01");
    findings.push(`AUTON-01 (BOT_1001_SPOOF_VETO): \`Citizen-ID: BOT-1001\` is reserved exclusively for \`${BOT_1001_LOGIN}\`.`);
  }
  if (verifiedBot || claimedBot) {
    for (const f of ctx.files || []) {
      const fn = String(f?.filename || f || "").replace(/\\/g, "/");
      for (const [scope, rx] of FORBIDDEN_SCOPES) {
        if (scope === "constitution_or_b2" && repo && repo !== "executive-specs") continue;
        if (scope === "sso_signing_or_jwks" && repo && repo !== "sso-core" && !/\.(?:pem|key|jwk)$/i.test(fn)) continue;
        if (rx.test(fn)) { ruleCodes.push("AUTON-02"); findings.push(`AUTON-02 (FORBIDDEN_AUTONOMOUS_SCOPE): \`${fn}\` violates \`${scope}\`.`); break; }
      }
    }
    if (baseRef === "main") {
      const verifiedSet = new Set((ctx.rosterVerifiedLogins || []).map((u) => String(u).toLowerCase()));
      const hasHumanApprove = (ctx.prReviews || []).some((r) => {
        const login = String(r?.user?.login || "").toLowerCase();
        const utype = String(r?.user?.type || "").toLowerCase();
        if (!login || utype === "bot" || login.endsWith("[bot]") || String(r?.state || "").toUpperCase() !== "APPROVED") return false;
        if (headSha && r.commit_id && r.commit_id !== headSha) return false;
        return verifiedSet.size === 0 || verifiedSet.has(login);
      });
      if (!hasHumanApprove) { ruleCodes.push("AUTON-03"); findings.push("AUTON-03 (HUMAN_CODEOWNER_APPROVAL_REQUIRED): `BOT-1001` cannot merge to `main` without `ROSTER_VERIFIED` human approval."); }
    }
  }
  if (verifiedBot && ctx.isBugfixPr && ctx.linkedIssue) {
    const issueText = [ctx.linkedIssue.body || "", ...(ctx.linkedIssue.comments || []).map((c) => c?.body || "")].join("\n");
    if (!RCA_DOSSIER_RE.test(issueText)) {
      ruleCodes.push("AUTON-06");
      findings.push(`AUTON-06 (RCA_DOSSIER_REQUIRED_BEFORE_PR): Linked issue #${ctx.linkedIssue.number || "?"} missing \`${RCA_DOSSIER_MARKER}\`.`);
    }
  }
  if (verifiedBot || ctx.enforceBotReplyGate) {
    const unanswered = findUnansweredHumanComments(ctx.prComments, ctx.prReviewComments, ctx.rosterVerifiedLogins, ctx.codeownersLogins, ctx.domainTeamLogins);
    if (unanswered.length > 0) {
      ruleCodes.push("AUTON-06");
      findings.push(`AUTON-06: UNANSWERED_HUMAN_REVIEW_COMMENT [${unanswered.map((u) => u.comment_id).join(", ")}].`);
    }
  }
  const lockedNums = new Set((ctx.infraLockedIssues || []).map((n) => String(n).replace(/^#/, "")));
  const li = ctx.linkedIssue;
  if (li) {
    const labels = (li.labels || []).map((l) => String(typeof l === "string" ? l : l?.name || "").toLowerCase());
    if (labels.includes(INFRA_LOCK_LABEL) || String(li.body || "").includes(INFRA_LOCK_MARKER)) lockedNums.add(String(li.number || ""));
  }
  for (const m of prBody.matchAll(CLOSES_REF_RE)) {
    if (lockedNums.has(String(m[2]))) {
      ruleCodes.push("AUTON-06");
      findings.push(`AUTON-06 (INFRA_LOCK_REFS_ONLY): Issue #${m[2]} requires \`Refs\` (never \`Closes\`).`);
    }
  }
  return { isBot1001: verifiedBot, claimsBot1001: claimedBot, ruleCodes: [...new Set(ruleCodes)], findings, veto: ruleCodes.length > 0 };
}
