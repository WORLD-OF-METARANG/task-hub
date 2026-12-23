/**
 * GOV-AUTONOMY-15 (AUTON-04) Zero-Inflation 64%/36% XP Settlement Engine (<= 140 LOC).
 */

export const BOT_XP_PCT = 64;
export const HUMAN_SUPERVISOR_XP_PCT = 36;
export const DUPLICATE_SUPERVISOR_BONUS_PCT = 0;

function round2(n) {
  return Math.round((Number(n) + Number.EPSILON) * 100) / 100;
}

/**
 * Issue reporters are NEVER disqualified from reviewing and earning the 36% human specialist split.
 * Only actual PR commit co-authors (excluding the issue reporter) are disqualified from self-review.
 */
export function filterDisqualifiedCoAuthors(prCoAuthors = [], issueReporterLogin = "") {
  const reporter = String(issueReporterLogin || "").trim().toLowerCase();
  const out = new Set();
  for (const raw of prCoAuthors || []) {
    const login = String(raw || "").trim().toLowerCase();
    if (!login) continue;
    if (reporter && login === reporter) continue;
    out.add(login);
  }
  return out;
}

/**
 * Compute exact zero-inflation 64% BOT-1001 / 36% approving Human Specialist XP split.
 * Conservation invariant: botXp + humanSupervisorXp === round2(totalXp) (0.0 drift),
 * with 0% duplicate +20% supervisor bonus.
 */
export function computeAutonomyXpSplit({
  totalXp,
  approvingHumanLogin,
  approvingHumanCitizenId = "",
  prCoAuthors = [],
  issueReporterLogin = "",
} = {}) {
  const baseXp = round2(Math.max(0, Number(totalXp || 0)));
  const approver = String(approvingHumanLogin || "").trim();
  const approverLower = approver.toLowerCase();
  const disqualified = filterDisqualifiedCoAuthors(prCoAuthors, issueReporterLogin);

  if (!approver || approverLower.endsWith("[bot]") || disqualified.has(approverLower)) {
    return {
      ok: false,
      rule_code: "AUTON-04",
      error: !approver
        ? "MISSING_APPROVING_HUMAN_SPECIALIST"
        : approverLower.endsWith("[bot]")
          ? "BOT_CANNOT_CLAIM_HUMAN_SUPERVISOR_SPLIT"
          : "CO_AUTHOR_DISQUALIFIED_FROM_SUPERVISOR_SPLIT",
      total_xp: baseXp,
      bot_xp: 0,
      human_supervisor_xp: 0,
      duplicate_supervisor_bonus_xp: 0,
      drift: 0,
    };
  }

  const botXp = round2((baseXp * BOT_XP_PCT) / 100);
  const humanXp = round2(baseXp - botXp);
  const drift = round2(botXp + humanXp - baseXp);

  return {
    ok: true,
    rule_code: "AUTON-04",
    total_xp: baseXp,
    bot_agent_id: "BOT-1001",
    bot_pct: BOT_XP_PCT,
    bot_xp: botXp,
    human_supervisor_login: approver,
    human_supervisor_citizen_id: String(approvingHumanCitizenId || "").trim().toUpperCase(),
    human_supervisor_pct: HUMAN_SUPERVISOR_XP_PCT,
    human_supervisor_xp: humanXp,
    duplicate_supervisor_bonus_pct: DUPLICATE_SUPERVISOR_BONUS_PCT,
    duplicate_supervisor_bonus_xp: 0,
    drift,
  };
}

export function applySettlementToTreasury(treasuryDoc, settlement, meta = {}) {
  const doc = structuredClone(treasuryDoc || {});
  if (!settlement?.ok) return doc;
  doc.treasury_xp_balance = round2(Number(doc.treasury_xp_balance || 0) + settlement.bot_xp);
  doc.total_credited_xp = round2(Number(doc.total_credited_xp || 0) + settlement.bot_xp);
  doc.total_human_supervisor_xp_awarded = round2(
    Number(doc.total_human_supervisor_xp_awarded || 0) + settlement.human_supervisor_xp
  );
  doc.settlements = Array.isArray(doc.settlements) ? doc.settlements : [];
  doc.settlements.push({
    task_uid: String(meta.taskUid || ""),
    repo: String(meta.repo || ""),
    pr_number: meta.prNumber ?? null,
    total_xp: settlement.total_xp,
    bot_xp: settlement.bot_xp,
    human_supervisor_login: settlement.human_supervisor_login,
    human_supervisor_citizen_id: settlement.human_supervisor_citizen_id,
    human_supervisor_xp: settlement.human_supervisor_xp,
    drift: settlement.drift,
    settled_at: String(meta.settledAt || new Date().toISOString()),
  });
  doc.updated_at = String(meta.settledAt || new Date().toISOString());
  return doc;
}
