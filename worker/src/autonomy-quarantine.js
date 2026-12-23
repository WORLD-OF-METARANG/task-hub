/**
 * GOV-AUTONOMY-15 (AUTON-05) Mirrored 64%/36% RCA Penalty & Domain Quarantine (<= 140 LOC).
 */

import { BOT_XP_PCT, HUMAN_SUPERVISOR_XP_PCT } from "./autonomy-xp-settlement.js";

export const CYBER_SECURITY_BALE_CHAT_ID = "5598386950";
export const ARCHITECT_BALE_MENTION = "[مدیریت گیت](uid:1296860573)";
export const QUARANTINE_MINUTES = 60;
export const HALT_FAULT_THRESHOLD_7D = 2;

function round2(n) {
  return Math.round((Number(n) + Number.EPSILON) * 100) / 100;
}

export function computeMirroredRcaPenalty({ penaltyXp, approvingHumanLogin, approvingHumanCitizenId = "" } = {}) {
  const absPenalty = round2(Math.abs(Number(penaltyXp || 0)));
  const botDebit = round2((absPenalty * BOT_XP_PCT) / 100);
  const humanDebit = round2(absPenalty - botDebit);
  return {
    rule_code: "AUTON-05",
    total_penalty_xp: -absPenalty,
    bot_agent_id: "BOT-1001",
    bot_debit_xp: -botDebit,
    human_supervisor_login: String(approvingHumanLogin || "").trim(),
    human_supervisor_citizen_id: String(approvingHumanCitizenId || "").trim().toUpperCase(),
    human_debit_xp: -humanDebit,
    drift: round2(botDebit + humanDebit - absPenalty),
  };
}

export function evaluateDomainQuarantine(botProfileDoc, { domain, repo, incidentId, nowIso = new Date().toISOString() } = {}) {
  const profile = structuredClone(botProfileDoc || {});
  const nowMs = Date.parse(nowIso);
  const sevenDaysMs = 7 * 24 * 60 * 60 * 1000;
  const history = (Array.isArray(profile.fault_history_7d) ? profile.fault_history_7d : []).filter(
    (e) => Number.isFinite(Date.parse(e?.occurred_at)) && nowMs - Date.parse(e.occurred_at) <= sevenDaysMs
  );
  const entry = {
    incident_id: String(incidentId || ""),
    domain: String(domain || repo || "unknown"),
    repo: String(repo || ""),
    occurred_at: nowIso,
  };
  history.push(entry);
  profile.fault_history_7d = history;

  const quarantineUntil = new Date(nowMs + QUARANTINE_MINUTES * 60 * 1000).toISOString();
  profile.quarantined_domains = profile.quarantined_domains && typeof profile.quarantined_domains === "object"
    ? profile.quarantined_domains
    : {};
  profile.quarantined_domains[entry.domain] = {
    quarantined_until: quarantineUntil,
    incident_id: entry.incident_id,
    repo: entry.repo,
  };

  const halted = history.length >= HALT_FAULT_THRESHOLD_7D;
  profile.status = halted ? "HALTED_ARCHITECT_REVIEW" : "QUARANTINED_DOMAIN";
  profile.updated_at = nowIso;

  return {
    profile,
    halted,
    fault_count_7d: history.length,
    quarantined_until: quarantineUntil,
    domain: entry.domain,
  };
}

export function buildAutonomyQuarantineAlert({ repo, domain, incidentId, penalty, quarantine }) {
  const statusTag = quarantine.halted ? "HALTED_ARCHITECT_REVIEW" : `QUARANTINED_${QUARANTINE_MINUTES}M`;
  const lines = [
    `[AUTONOMY-QUARANTINE] GOV-AUTONOMY-15 (AUTON-05) — ${statusTag}`,
    `Repo: WORLD-OF-METARANG/${repo} | Domain: ${domain} | Incident: ${incidentId}`,
    `Mirrored Penalty: BOT-1001 ${penalty.bot_debit_xp} XP (64%) | @${penalty.human_supervisor_login || "unassigned"} ${penalty.human_debit_xp} XP (36%)`,
    `7-Day Fault Count: ${quarantine.fault_count_7d} | Quarantined Until: ${quarantine.quarantined_until}`,
    `Escalation: ${ARCHITECT_BALE_MENTION}`,
  ];
  return {
    tag: "[AUTONOMY-QUARANTINE]",
    bale_channels: [CYBER_SECURITY_BALE_CHAT_ID, "task-hub", String(repo || "")],
    markdown: lines.join("\n"),
  };
}
