/**
 * WORLD-OF-METARANG Task Hub — Automated 75% Self-Remediation Penalty Forgiveness Hook
 * Protocol: GOV-PROTO-2026-001 (`MR-BUG-WAVE1-GREEN-MAIN-AND-CI-SWEEP`)
 *
 * Whenever a merged PR closes a forensic bug Task-UID linked to one or more incidents in
 * `ledger/accountability-log.json`:
 *   - If `merged_pr_author_login.toLowerCase() === attributed_author_login.toLowerCase()`
 *     AND the PR passed CI with a regression test:
 *       -> Transition incident to `remediation_status: "SELF_REMEDIATED"`, `self_remediated: true`
 *       -> Apply 75% penalty forgiveness:
 *          `effective_penalty_xp = round(base_escalated_penalty_xp * 0.25, 1)`
 *          `forgiven_xp = round(|base_escalated_penalty_xp - effective_penalty_xp|, 1)`
 *   - If resolved by a different contributor than the attributed author:
 *       -> Transition incident to `remediation_status: "REMEDIATED_BY_PEER"`, `self_remediated: false`
 *       -> Keep original author's full historical penalty intact (`forgiven_xp = 0`),
 *          while the solver receives full task `+XP` via `verified-completions.json`.
 */

export const REGRESSION_TEST_FILE_RE =
  /(?:^|\/)(?:__tests__|tests?)\/|(?:^|\/)(?:test_|spec_)|(?:^|\/)(?:tests?|specs?)\.[a-z0-9]+$|(?:[._-](?:tests?|specs?)\.)|(?:(?:Test|Tests|Spec|Specs)\.[a-z0-9]+$)|(?:\.t\.sol$)/i;

const FINDING_ID_FROM_UID_RE =
  /^MR-(?:FIX|AUDIT)-[A-Z0-9]+-((?:SEC|PERF|DEBT|ARCH|GAP)-[A-Z0-9-]+)$/i;

const FAILED_CHECK_CONCLUSIONS = new Set([
  "failure",
  "timed_out",
  "action_required",
]);

export function normalizeGithubLogin(login) {
  return String(login || "").trim().replace(/^@+/, "").trim();
}

export function normalizeRepoSlug(repo) {
  return String(repo || "")
    .trim()
    .replace(/^WORLD-OF-METARANG\//i, "")
    .trim()
    .toLowerCase();
}

export function hasRegressionTestFile(files = []) {
  if (!Array.isArray(files)) return false;
  return files.some((f) => {
    const fname = typeof f === "string" ? f : String(f?.filename || "");
    const status = typeof f === "string" ? "modified" : String(f?.status || "modified");
    return status !== "removed" && REGRESSION_TEST_FILE_RE.test(fname);
  });
}

export function didCiCheckRunsPass(checkRuns = []) {
  if (!Array.isArray(checkRuns) || checkRuns.length === 0) return true;
  const latestByName = new Map();
  let idx = 0;
  for (const run of checkRuns) {
    idx += 1;
    const status = String(run?.status || "").toLowerCase();
    const conclusion = String(run?.conclusion || "").toLowerCase();
    if (status !== "completed" || conclusion === "cancelled") continue;
    const key = String(run?.name || `check-${idx}`).trim().toLowerCase();
    const prev = latestByName.get(key);
    const ts = String(run?.completed_at || run?.started_at || "");
    const prevTs = String(prev?.completed_at || prev?.started_at || "");
    const id = Number(run?.id || idx);
    const prevId = Number(prev?.id || 0);
    if (!prev || ts > prevTs || (ts === prevTs && id >= prevId)) {
      latestByName.set(key, { conclusion, completed_at: ts, id });
    }
  }
  for (const entry of latestByName.values()) {
    if (FAILED_CHECK_CONCLUSIONS.has(entry.conclusion)) return false;
  }
  return true;
}

export function extractFindingIdFromTaskUid(taskUid) {
  const uid = String(taskUid || "").trim().toUpperCase();
  const m = uid.match(FINDING_ID_FROM_UID_RE);
  return m ? m[1].toUpperCase() : "";
}

function round1(val) {
  return Math.round(Number(val || 0) * 10) / 10;
}

function resolveBaseEscalatedPenalty(record) {
  if (record.base_escalated_penalty_xp !== undefined && record.base_escalated_penalty_xp !== null) {
    const v = Number(record.base_escalated_penalty_xp);
    return round1(v > 0 ? -v : v);
  }
  if (record.effective_xp_penalty !== undefined && record.effective_xp_penalty !== null) {
    const v = Number(record.effective_xp_penalty);
    return round1(v > 0 ? -v : v);
  }
  const base = Number(record.base_xp_penalty ?? -150);
  const mult = Number(record.repeat_escalation_multiplier ?? 1.0);
  const calc = base * mult;
  return round1(calc > 0 ? -calc : calc);
}

export function applyRemediationToAccountabilityLog({
  accountabilityDoc,
  dispatchStateDoc = null,
  taskUids = [],
  targetRepo = "",
  prAuthorLogin = "",
  commitAuthors = [],
  prUrl = "",
  prNumber = null,
  mergedAt = "",
  hasRegressionTest = false,
  ciPassed = true,
  explicitIncidentIds = [],
  explicitFindingIds = [],
} = {}) {
  const records = Array.isArray(accountabilityDoc?.records) ? accountabilityDoc.records : [];
  const cleanAuthor = normalizeGithubLogin(prAuthorLogin);
  const cleanRepo = normalizeRepoSlug(targetRepo);
  const dispatchedMap = dispatchStateDoc?.dispatched && typeof dispatchStateDoc.dispatched === "object"
    ? dispatchStateDoc.dispatched
    : {};

  const normalizedUids = [...new Set((Array.isArray(taskUids) ? taskUids : [taskUids])
    .map((u) => String(u || "").trim().toUpperCase())
    .filter(Boolean))];

  const candidateTaskUids = new Map();
  const candidateFindingKeys = new Map();
  const candidateIncidentIds = new Map();

  for (const incId of Array.isArray(explicitIncidentIds) ? explicitIncidentIds : []) {
    const cleanInc = String(incId || "").trim().toUpperCase();
    if (cleanInc) candidateIncidentIds.set(cleanInc, normalizedUids[0] || "");
  }

  for (const fId of Array.isArray(explicitFindingIds) ? explicitFindingIds : []) {
    const cleanF = String(fId || "").trim().toUpperCase();
    if (cleanF && cleanRepo) {
      candidateFindingKeys.set(`${cleanRepo}::${cleanF}`, normalizedUids[0] || "");
    }
  }

  for (const uid of normalizedUids) {
    candidateTaskUids.set(uid, uid);
    const dEntry = dispatchedMap[uid] || null;
    const dRepo = normalizeRepoSlug(dEntry?.target_repo || cleanRepo);
    const findingId = String(dEntry?.finding_id || extractFindingIdFromTaskUid(uid) || "")
      .trim()
      .toUpperCase();
    if (findingId && dRepo) {
      candidateFindingKeys.set(`${dRepo}::${findingId}`, uid);
    }
    if (Array.isArray(dEntry?.incident_ids)) {
      for (const incId of dEntry.incident_ids) {
        const cleanInc = String(incId || "").trim().toUpperCase();
        if (cleanInc) candidateIncidentIds.set(cleanInc, uid);
      }
    }
  }

  if (
    !records.length ||
    !cleanAuthor ||
    (candidateTaskUids.size === 0 && candidateFindingKeys.size === 0 && candidateIncidentIds.size === 0)
  ) {
    return {
      updatedCount: 0,
      selfRemediatedCount: 0,
      peerRemediatedCount: 0,
      totalForgivenXp: 0,
      transitions: [],
    };
  }

  const transitions = [];
  let updatedCount = 0;
  let selfRemediatedCount = 0;
  let peerRemediatedCount = 0;
  let totalForgivenXp = 0;

  for (const rec of records) {
    const recIncId = String(rec.incident_id || "").trim().toUpperCase();
    const recTaskUid = String(rec.task_uid || "").trim().toUpperCase();
    const recFindingId = String(rec.finding_id || "").trim().toUpperCase();
    const recRepo = normalizeRepoSlug(rec.pilot_repo || rec.repository || "");

    let matchedUid = null;
    if (recIncId && candidateIncidentIds.has(recIncId)) {
      matchedUid = candidateIncidentIds.get(recIncId);
    } else if (recTaskUid && candidateTaskUids.has(recTaskUid)) {
      matchedUid = candidateTaskUids.get(recTaskUid);
    } else if (recFindingId && recRepo && candidateFindingKeys.has(`${recRepo}::${recFindingId}`)) {
      matchedUid = candidateFindingKeys.get(`${recRepo}::${recFindingId}`);
    }

    if (!matchedUid) continue;

    const attributedLogin = normalizeGithubLogin(rec.responsible_author?.github_login);
    if (!attributedLogin) continue;

    const baseEscalated = resolveBaseEscalatedPenalty(rec);
    const forgivenessPct = Number(rec.self_remediation_forgiveness_pct || 75);
    const allPrAuthors = new Set([
      cleanAuthor.toLowerCase(),
      ...(Array.isArray(commitAuthors) ? commitAuthors.map((a) => normalizeGithubLogin(a).toLowerCase()).filter(Boolean) : []),
    ]);
    const isSameAuthor = allPrAuthors.has(attributedLogin.toLowerCase());
    const prevStatus = String(rec.remediation_status || "").toUpperCase();

    if (isSameAuthor) {
      if (!hasRegressionTest || ciPassed === false) {
        continue;
      }
      const effectivePenalty = round1(baseEscalated * (1 - forgivenessPct / 100));
      const forgivenXp = round1(Math.abs(baseEscalated - effectivePenalty));

      const alreadySame =
        prevStatus === "SELF_REMEDIATED" &&
        rec.self_remediated === true &&
        Number(rec.effective_penalty_xp) === effectivePenalty &&
        Number(rec.forgiven_xp) === forgivenXp;

      rec.remediation_status = "SELF_REMEDIATED";
      rec.self_remediated = true;
      rec.base_escalated_penalty_xp = baseEscalated;
      rec.effective_penalty_xp = effectivePenalty;
      rec.forgiven_xp = forgivenXp;
      rec.remediated_by = `@${cleanAuthor}`;
      rec.remediated_task_uid = matchedUid;
      if (prUrl) rec.remediated_pr_url = prUrl;
      if (prNumber !== null && prNumber !== undefined) rec.remediated_pr_number = Number(prNumber);
      rec.remediated_at = mergedAt || new Date().toISOString();
      rec.regression_test_verified = true;
      rec.ci_passed_verified = true;

      if (!alreadySame) {
        updatedCount += 1;
        selfRemediatedCount += 1;
        totalForgivenXp = round1(totalForgivenXp + forgivenXp);
        transitions.push({
          incident_id: rec.incident_id,
          finding_id: rec.finding_id || null,
          task_uid: matchedUid,
          repository: recRepo,
          remediation_status: "SELF_REMEDIATED",
          attributed_author: `@${attributedLogin}`,
          remediated_by: `@${cleanAuthor}`,
          base_escalated_penalty_xp: baseEscalated,
          effective_penalty_xp: effectivePenalty,
          forgiven_xp: forgivenXp,
          pr_url: prUrl || null,
        });
      }
    } else {
      // Do not downgrade an already SELF_REMEDIATED record
      if (prevStatus === "SELF_REMEDIATED" || rec.self_remediated === true) {
        continue;
      }
      const alreadyPeer =
        prevStatus === "REMEDIATED_BY_PEER" &&
        rec.self_remediated === false &&
        Number(rec.effective_penalty_xp) === baseEscalated &&
        Number(rec.forgiven_xp) === 0;

      rec.remediation_status = "REMEDIATED_BY_PEER";
      rec.self_remediated = false;
      rec.base_escalated_penalty_xp = baseEscalated;
      rec.effective_penalty_xp = baseEscalated;
      rec.forgiven_xp = 0.0;
      rec.remediated_by = `@${cleanAuthor}`;
      rec.remediated_task_uid = matchedUid;
      if (prUrl) rec.remediated_pr_url = prUrl;
      if (prNumber !== null && prNumber !== undefined) rec.remediated_pr_number = Number(prNumber);
      rec.remediated_at = mergedAt || new Date().toISOString();
      rec.regression_test_verified = Boolean(hasRegressionTest);
      rec.ci_passed_verified = Boolean(ciPassed);

      if (!alreadyPeer) {
        updatedCount += 1;
        peerRemediatedCount += 1;
        transitions.push({
          incident_id: rec.incident_id,
          finding_id: rec.finding_id || null,
          task_uid: matchedUid,
          repository: recRepo,
          remediation_status: "REMEDIATED_BY_PEER",
          attributed_author: `@${attributedLogin}`,
          remediated_by: `@${cleanAuthor}`,
          base_escalated_penalty_xp: baseEscalated,
          effective_penalty_xp: baseEscalated,
          forgiven_xp: 0.0,
          pr_url: prUrl || null,
        });
      }
    }
  }

  return {
    updatedCount,
    selfRemediatedCount,
    peerRemediatedCount,
    totalForgivenXp,
    transitions,
  };
}
