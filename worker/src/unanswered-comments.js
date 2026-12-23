/**
 * Tier-1 unanswered-human-comment detector shared by AUTON-06 guards (<= 140 LOC).
 */
import { computeTier1AuthorizedReviewers } from "./tier1-reviewers.js";

const BOT_1001_LOGIN = "metarang-bot-1001[bot]";
const BOT_REPLY_RE = /<!--\s*METARANG-BOT-REVIEW-REPLY:\s*(\d+)\s*-->/gi;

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
