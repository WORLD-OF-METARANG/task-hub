/**
 * Option B strict Tier-1 reviewer set (<= 140 LOC).
 */
export const ARCHITECT_LOGIN = "hosseinqadiri";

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
