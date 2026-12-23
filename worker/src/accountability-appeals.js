// ============================================================================
// WORLD-OF-METARANG — Owner-Authenticated Specialist Defense & Penalty Appeal Gate
// Enforces strict GitHub webhook actor identity verification against
// ledger/accountability-log.json before persisting any defense or evidence to
// ledger/accountability-appeals.json.
// ============================================================================

export const APPEAL_REMEDIES = new Set([
  "ANNUL_PENALTY",
  "RECLASSIFY_BASELINE_OR_TEMPLATE",
  "RECALCULATE_WEIGHT",
]);

export const APPEAL_INITIAL_STATUS = "APPEAL_FILED_PENDING_AI_ARBITRATION";
export const APPEAL_UNAUTHORIZED_LABEL = "appeal:unauthorized-actor";
export const APPEAL_VERIFIED_LABEL = "appeal:verified-owner";
export const APPEAL_ARBITRATION_QUEUE_LABEL = "stage:arbitration-queue";

export const UNAUTHORIZED_NOTICE_FA =
  "⛔ رد خودکار: ثبت دفاعیه و مستندات فقط با حساب گیت‌هاب صاحب همین کارنامه مجاز است";

export function normalizeGithubLogin(raw) {
  return String(raw || "")
    .trim()
    .replace(/^@+/, "")
    .trim();
}

export function isValidCitizenId(value) {
  return /^HM-\d{4,10}$/i.test(String(value || "").trim());
}

export function isAccountabilityAppealIssue(issue) {
  if (!issue) return false;
  const title = String(issue.title || "");
  if (/\[APPEAL-DEFENSE\]/i.test(title) || /APPEAL-DEFENSE/i.test(title)) {
    return true;
  }
  const labels = Array.isArray(issue.labels)
    ? issue.labels.map((l) => String(typeof l === "string" ? l : l?.name || "").toLowerCase())
    : [];
  return labels.some(
    (name) =>
      name === "appeal:accountability-defense" ||
      name === "appeal-defense" ||
      name.includes("appeal-defense")
  );
}

export function isAppealSlashCommand(commentBody) {
  return /^\s*\/appeal\b/im.test(String(commentBody || ""));
}

function cleanFormSectionValue(raw) {
  const txt = String(raw || "").trim();
  if (!txt || /^_No response_$/i.test(txt)) return "";
  return txt;
}

export function parseIssueFormSections(body) {
  const sections = {};
  const text = String(body || "").replace(/\r\n/g, "\n");
  const matches = [...text.matchAll(/^###\s+(.+?)\s*$/gm)];
  for (let i = 0; i < matches.length; i++) {
    const heading = matches[i][1].trim();
    const start = matches[i].index + matches[i][0].length;
    const end = i + 1 < matches.length ? matches[i + 1].index : text.length;
    sections[heading] = cleanFormSectionValue(text.slice(start, end));
  }
  return sections;
}

function findSection(sections, patterns) {
  for (const [heading, value] of Object.entries(sections)) {
    for (const pat of patterns) {
      if (pat.test(heading)) return value;
    }
  }
  return "";
}

export function extractIncidentIds(raw) {
  const text = String(raw || "");
  const explicitMatches = text.match(/\bINC-[A-Z0-9-]+\b/gi) || [];
  const seen = new Set();
  const out = [];
  for (const m of explicitMatches) {
    const norm = m.toUpperCase();
    if (!seen.has(norm)) {
      seen.add(norm);
      out.push(norm);
    }
  }
  if (out.length > 0) return out;
  for (const part of text.split(/[,\n;]+/)) {
    const cleaned = part.replace(/[`'"\s]/g, "").trim().toUpperCase();
    if (cleaned && cleaned.length >= 3 && !seen.has(cleaned)) {
      seen.add(cleaned);
      out.push(cleaned);
    }
  }
  return out;
}

export function extractEvidenceLinks(raw) {
  const lines = String(raw || "")
    .replace(/\r\n/g, "\n")
    .split(/\n+/)
    .map((l) => l.replace(/^[-*•\d.)\s]+/, "").trim())
    .filter((l) => l.length >= 4);
  const seen = new Set();
  const out = [];
  for (const item of lines) {
    if (!seen.has(item)) {
      seen.add(item);
      out.push(item);
    }
  }
  return out;
}

export function normalizeRequestedRemedy(raw) {
  const candidate = String(raw || "").trim().toUpperCase();
  if (APPEAL_REMEDIES.has(candidate)) return candidate;
  if (candidate.includes("RECLASSIFY")) return "RECLASSIFY_BASELINE_OR_TEMPLATE";
  if (candidate.includes("RECALC") || candidate.includes("WEIGHT")) return "RECALCULATE_WEIGHT";
  return "ANNUL_PENALTY";
}

export function parseAppealSubmissionFromIssueBody(body) {
  const sections = parseIssueFormSections(body);
  const text = String(body || "").replace(/\r\n/g, "\n");

  const targetProfileRaw =
    findSection(sections, [/Target Profile GitHub Login/i, /نام کاربری گیت‌هاب صاحب کارنامه/]) ||
    (text.match(/(?:Target Profile GitHub Login|profile_owner_login)\s*:\s*@?([A-Za-z0-9-]+)/i)?.[1] || "");

  const citizenIdRaw =
    findSection(sections, [/Citizen-ID/i, /شناسه شهروندی/]) ||
    (text.match(/Citizen-ID\s*:\s*(HM-\d{4,10}|PENDING_CITIZEN_BINDING)/i)?.[1] || "");

  const incidentIdsRaw =
    findSection(sections, [/Contested Incident ID/i, /شناسه حادثه/]) ||
    (text.match(/(?:Contested Incident IDs?|incident_ids?)\s*:\s*([^\n]+)/i)?.[1] || "");

  const remedyRaw =
    findSection(sections, [/Requested Remedy/i, /درخواست اصلاحی/]) ||
    (text.match(/(?:Requested Remedy|requested_remedy)\s*:\s*([A-Z_]+)/i)?.[1] || "");

  const defenseStatement =
    findSection(sections, [/Defense\s*&\s*Technical Explanation/i, /متن دفاعیه/]) ||
    (text.match(/(?:Defense Statement|defense_statement)\s*:\s*([\s\S]+?)(?:\n(?:Evidence|evidence_links)\s*:|$)/i)?.[1]?.trim() || "");

  const evidenceRaw =
    findSection(sections, [/Supporting Evidence/i, /لینک مستندات/]) ||
    (text.match(/(?:Evidence Links?|evidence_links)\s*:\s*([\s\S]+)$/i)?.[1]?.trim() || "");

  return {
    target_profile_login: normalizeGithubLogin(targetProfileRaw),
    citizen_id: isValidCitizenId(citizenIdRaw) ? citizenIdRaw.trim().toUpperCase() : "PENDING_CITIZEN_BINDING",
    incident_ids: extractIncidentIds(incidentIdsRaw),
    requested_remedy: normalizeRequestedRemedy(remedyRaw),
    defense_statement: defenseStatement.trim(),
    evidence_links: extractEvidenceLinks(evidenceRaw),
  };
}

export function parseAppealSlashCommand(commentBody, fallbackIssueBody = "") {
  const text = String(commentBody || "").replace(/\r\n/g, "\n").trim();
  const firstLine = text.split("\n")[0] || "";
  const restLines = text.split("\n").slice(1).join("\n").trim();

  // Syntax examples:
  // /appeal INC-2026-001,INC-2026-WN-009 remedy=ANNUL_PENALTY owner=@hosseinqadiri
  // Defense statement...
  // Evidence: https://...
  const ownerMatch = text.match(/\b(?:owner|profile|target)\s*=\s*@?([A-Za-z0-9-]+)\b/i);
  const remedyMatch = text.match(/\bremedy\s*=\s*([A-Z_]+)\b/i);
  const cidMatch = text.match(/\bcitizen_id\s*=\s*(HM-\d{4,10})\b/i);
  const incidentIds = extractIncidentIds(firstLine);

  let defenseStatement = restLines;
  let evidenceRaw = "";
  const evSplit = restLines.match(/([\s\S]*?)\n(?:Evidence|Evidence Links|مستندات)\s*:\s*([\s\S]*)$/i);
  if (evSplit) {
    defenseStatement = evSplit[1].trim();
    evidenceRaw = evSplit[2].trim();
  } else {
    const inlineUrls = restLines.match(/https?:\/\/\S+/gi) || [];
    evidenceRaw = inlineUrls.join("\n");
  }

  if (!defenseStatement) {
    // Allow single-line `/appeal INC-2026-001 <reason>`
    const stripped = firstLine
      .replace(/^\s*\/appeal\b/i, "")
      .replace(/\bINC-[A-Z0-9-]+\b/gi, "")
      .replace(/\b(?:owner|profile|target|remedy|citizen_id)\s*=\s*\S+/gi, "")
      .replace(/[,;]+/g, " ")
      .trim();
    defenseStatement = stripped;
  }

  const fallback = fallbackIssueBody ? parseAppealSubmissionFromIssueBody(fallbackIssueBody) : null;
  return {
    target_profile_login: normalizeGithubLogin(ownerMatch?.[1] || fallback?.target_profile_login || ""),
    citizen_id: cidMatch?.[1]
      ? cidMatch[1].toUpperCase()
      : fallback?.citizen_id || "PENDING_CITIZEN_BINDING",
    incident_ids: incidentIds.length > 0 ? incidentIds : fallback?.incident_ids || [],
    requested_remedy: normalizeRequestedRemedy(remedyMatch?.[1] || fallback?.requested_remedy || "ANNUL_PENALTY"),
    defense_statement: defenseStatement.trim(),
    evidence_links: extractEvidenceLinks(evidenceRaw),
  };
}

export function getIncidentOwnerRoles(record) {
  if (!record || typeof record !== "object") return [];
  const roles = [];
  const authorLogin = normalizeGithubLogin(
    record.attributed_author_login || record.responsible_author?.github_login || ""
  );
  if (authorLogin) {
    const baseEff = Number(
      record.effective_xp_penalty !== undefined ? record.effective_xp_penalty : record.base_xp_penalty || 0
    );
    const activeAuthorXp = record.self_remediated
      ? Number((baseEff * (1 - Number(record.self_remediation_forgiveness_pct || 75) / 100)).toFixed(1))
      : Number(baseEff.toFixed(1));
    roles.push({
      role: "author",
      login: authorLogin,
      citizen_id: record.responsible_author?.citizen_id || "PENDING_CITIZEN_BINDING",
      active_xp: activeAuthorXp,
    });
  }

  const pm = record.preview_miss_reviewer || {};
  const pmLogin = normalizeGithubLogin(
    record.preview_miss_reviewer_login || (pm.applicable ? pm.github_login : "")
  );
  if (pmLogin && (pm.applicable || Boolean(record.preview_miss_reviewer_login))) {
    const pmXp = Number(pm.xp_penalty !== undefined ? pm.xp_penalty : 0);
    roles.push({
      role: "preview_miss_reviewer",
      login: pmLogin,
      citizen_id: pm.citizen_id || "PENDING_CITIZEN_BINDING",
      active_xp: Number(pmXp.toFixed(1)),
    });
  }
  return roles;
}

export function resolveAppealOwnership(accountabilityDoc, incidentIds, declaredTargetLogin, senderLogin) {
  const records = Array.isArray(accountabilityDoc?.records) ? accountabilityDoc.records : [];
  const byId = new Map();
  for (const r of records) {
    if (r?.incident_id) {
      byId.set(String(r.incident_id).toUpperCase(), r);
    }
  }

  const cleanSender = normalizeGithubLogin(senderLogin);
  const cleanDeclaredTarget = normalizeGithubLogin(declaredTargetLogin);

  if (!cleanSender) {
    return {
      authorized: false,
      reason: "missing_sender_login",
      expectedOwnerLogin: cleanDeclaredTarget || null,
      matchedRecords: [],
      contestedXp: 0,
      resolvedCitizenId: "PENDING_CITIZEN_BINDING",
    };
  }

  if (cleanDeclaredTarget && cleanSender.toLowerCase() !== cleanDeclaredTarget.toLowerCase()) {
    return {
      authorized: false,
      reason: "sender_mismatch_target_profile",
      expectedOwnerLogin: cleanDeclaredTarget,
      matchedRecords: [],
      contestedXp: 0,
      resolvedCitizenId: "PENDING_CITIZEN_BINDING",
    };
  }

  if (!Array.isArray(incidentIds) || incidentIds.length === 0) {
    return {
      authorized: false,
      reason: "no_incident_ids_provided",
      expectedOwnerLogin: cleanDeclaredTarget || null,
      matchedRecords: [],
      contestedXp: 0,
      resolvedCitizenId: "PENDING_CITIZEN_BINDING",
    };
  }

  const matchedRecords = [];
  let contestedXp = 0;
  let resolvedCitizenId = "PENDING_CITIZEN_BINDING";
  let canonicalOwnerLogin = cleanDeclaredTarget || cleanSender;

  for (const rawId of incidentIds) {
    const incId = String(rawId || "").trim().toUpperCase();
    const rec = byId.get(incId);
    if (!rec) {
      return {
        authorized: false,
        reason: `unknown_incident:${incId}`,
        expectedOwnerLogin: cleanDeclaredTarget || null,
        matchedRecords: [],
        contestedXp: 0,
        resolvedCitizenId: "PENDING_CITIZEN_BINDING",
      };
    }

    const roles = getIncidentOwnerRoles(rec);
    const matchingRoles = roles.filter((r) => r.login.toLowerCase() === cleanSender.toLowerCase());
    if (matchingRoles.length === 0) {
      const actualOwner = roles[0]?.login || cleanDeclaredTarget || "unknown";
      return {
        authorized: false,
        reason: `unauthorized_incident_owner:${incId}`,
        expectedOwnerLogin: actualOwner,
        matchedRecords: [],
        contestedXp: 0,
        resolvedCitizenId: "PENDING_CITIZEN_BINDING",
      };
    }

    for (const mr of matchingRoles) {
      contestedXp = Number((contestedXp + mr.active_xp).toFixed(1));
      canonicalOwnerLogin = mr.login;
      if (isValidCitizenId(mr.citizen_id)) {
        resolvedCitizenId = mr.citizen_id.toUpperCase();
      }
    }
    matchedRecords.push(rec);
  }

  return {
    authorized: true,
    reason: "verified_profile_owner",
    expectedOwnerLogin: canonicalOwnerLogin,
    matchedRecords,
    contestedXp,
    resolvedCitizenId,
  };
}

function defaultAppealsDocument(nowIso) {
  return {
    schema_version: "1.0.0",
    protocol_id: "GOV-PROTO-2026-001",
    schema_ref: "schema/accountability-appeals.schema.json",
    updated_at: nowIso,
    policy: {
      authentication_mode: "STRICT_GITHUB_WEBHOOK_OWNER_MATCH",
      allowed_remedies: [
        "ANNUL_PENALTY",
        "RECLASSIFY_BASELINE_OR_TEMPLATE",
        "RECALCULATE_WEIGHT",
      ],
      default_initial_status: APPEAL_INITIAL_STATUS,
    },
    appeals: {},
  };
}

export function buildAppealId(issueNumber, commentId = null, nowIso = new Date().toISOString()) {
  const year = String(nowIso).slice(0, 4) || "2026";
  if (commentId) {
    return `APL-${year}-I${issueNumber || 0}-C${commentId}`;
  }
  return `APL-${year}-${String(issueNumber || 0).padStart(4, "0")}`;
}

async function postIssueComment(env, helpers, repo, issueNumber, body) {
  return helpers.ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/issues/${issueNumber}/comments`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ body }),
  });
}

async function addIssueLabels(env, helpers, repo, issueNumber, labels) {
  return helpers.ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/issues/${issueNumber}/labels`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ labels }),
  });
}

async function closeUnauthorizedIssue(env, helpers, repo, issueNumber) {
  return helpers.ghFetch(env, `/repos/${env.GITHUB_ORG}/${repo}/issues/${issueNumber}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ state: "closed", state_reason: "not_planned" }),
  });
}

async function triggerRebuildLedgersWorkflow(env, helpers) {
  const hubRepo = env.HUB_REPO || "task-hub";
  const hubBranch = env.HUB_BRANCH || "main";
  try {
    await helpers.ghFetch(
      env,
      `/repos/${env.GITHUB_ORG}/${hubRepo}/actions/workflows/build-science-resume.yml/dispatches`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ref: hubBranch }),
      }
    );
    return true;
  } catch {
    return false;
  }
}

export async function handleAccountabilityAppealEvent(event, payload, env, helpers) {
  const hubRepo = env.HUB_REPO || "task-hub";
  const hubBranch = env.HUB_BRANCH || "main";
  const repoName = payload?.repository?.name || hubRepo;
  const issue = payload?.issue;
  const issueNumber = issue?.number;
  const senderLogin = normalizeGithubLogin(payload?.sender?.login || "");
  const senderId = Number(payload?.sender?.id || 0);
  const nowIso = new Date().toISOString();

  if (!issue || !issueNumber) {
    return { handled: false, status: "ignored_missing_issue" };
  }

  const isCommentEvent = event === "issue_comment" && payload?.action === "created";
  const isIssueEvent = event === "issues" && ["opened", "edited"].includes(payload?.action);

  if (!isCommentEvent && !isIssueEvent) {
    return { handled: false, status: "ignored_event_type" };
  }

  if (isIssueEvent && !isAccountabilityAppealIssue(issue)) {
    return { handled: false, status: "ignored_non_appeal_issue" };
  }

  if (isCommentEvent && !isAppealSlashCommand(payload?.comment?.body || "")) {
    return { handled: false, status: "ignored_non_appeal_comment" };
  }

  const submission = isCommentEvent
    ? parseAppealSlashCommand(payload.comment.body, issue.body || "")
    : parseAppealSubmissionFromIssueBody(issue.body || "");

  const accFile = await helpers.getRepoFile(env, hubRepo, "ledger/accountability-log.json", hubBranch);
  const accDoc = JSON.parse(accFile.text);

  const authCheck = resolveAppealOwnership(
    accDoc,
    submission.incident_ids,
    submission.target_profile_login,
    senderLogin
  );

  // HARD IDENTITY RULE: Strictly reject any actor whose GitHub login does not match the exact profile owner
  if (!authCheck.authorized) {
    const expectedDisp = authCheck.expectedOwnerLogin ? `@${authCheck.expectedOwnerLogin}` : "صاحب کارنامه";
    const rejectBody = [
      `### ${UNAUTHORIZED_NOTICE_FA}`,
      "",
      `- **Authenticated GitHub Actor (\`payload.sender.login\`):** \`@${senderLogin || "unknown"}\` (GitHub ID: \`${senderId || "N/A"}\`)`,
      `- **Required Profile Owner:** \`${expectedDisp}\``,
      `- **Rejection Reason:** \`${authCheck.reason}\``,
      "",
      "> **Automatic Rejection (English):** Defense statements and penalty appeals can ONLY be submitted by the exact GitHub account owning the targeted accountability record (`payload.sender.login === target_profile_owner`). Nothing has been written to `ledger/accountability-appeals.json` or any specialist report.",
    ].join("\n");

    await postIssueComment(env, helpers, repoName, issueNumber, rejectBody);
    await addIssueLabels(env, helpers, repoName, issueNumber, [APPEAL_UNAUTHORIZED_LABEL]);
    if (isIssueEvent || isAccountabilityAppealIssue(issue)) {
      await closeUnauthorizedIssue(env, helpers, repoName, issueNumber);
    }

    return {
      handled: true,
      accepted: false,
      status: "rejected_unauthorized_actor",
      reason: authCheck.reason,
      sender_login: senderLogin,
      expected_owner_login: authCheck.expectedOwnerLogin,
      ledger_written: false,
    };
  }

  // Verified profile owner: validate minimum statement content
  if (!submission.defense_statement || submission.defense_statement.length < 10) {
    const missingBody = [
      "### ⚠️ متن دفاعیه ناقص است | Incomplete Defense Statement",
      "",
      `حساب \`@${senderLogin}\` به عنوان صاحب کارنامه احراز هویت شد، اما متن دفاعیه (\`defense_statement\`) باید حداقل ۱۰ کاراکتر توضیحات فنی مستند داشته باشد. لطفاً فرم را ویرایش کرده و مستندات کامل را ثبت نمایید.`,
    ].join("\n");
    await postIssueComment(env, helpers, repoName, issueNumber, missingBody);
    return {
      handled: true,
      accepted: false,
      status: "rejected_incomplete_defense",
      sender_login: senderLogin,
      ledger_written: false,
    };
  }

  let appealsFile = null;
  let appealsDoc = defaultAppealsDocument(nowIso);
  try {
    appealsFile = await helpers.getRepoFile(env, hubRepo, "ledger/accountability-appeals.json", hubBranch);
    const parsed = JSON.parse(appealsFile.text);
    if (parsed && typeof parsed === "object") {
      appealsDoc = parsed;
      if (!appealsDoc.appeals || typeof appealsDoc.appeals !== "object" || Array.isArray(appealsDoc.appeals)) {
        appealsDoc.appeals = {};
      }
    }
  } catch {
    appealsFile = null;
  }

  const appealId = buildAppealId(issueNumber, isCommentEvent ? payload?.comment?.id : null, nowIso);
  const finalCitizenId = isValidCitizenId(authCheck.resolvedCitizenId)
    ? authCheck.resolvedCitizenId
    : submission.citizen_id;

  const existingRecord = appealsDoc.appeals[appealId];
  const appealRecord = {
    appeal_id: appealId,
    incident_id: submission.incident_ids[0] || null,
    incident_ids: submission.incident_ids,
    profile_owner_login: authCheck.expectedOwnerLogin,
    citizen_id: finalCitizenId,
    submitted_by_github_login: senderLogin,
    submitted_by_github_id: senderId || 1,
    submitted_at_utc: existingRecord?.submitted_at_utc || nowIso,
    issue_number: issueNumber,
    issue_url: issue.html_url || `https://github.com/${env.GITHUB_ORG}/${repoName}/issues/${issueNumber}`,
    contested_xp: authCheck.contestedXp,
    defense_statement: submission.defense_statement,
    evidence_links: submission.evidence_links,
    requested_remedy: submission.requested_remedy,
    status: APPEAL_INITIAL_STATUS,
    smart_arbitration_verdict: existingRecord?.smart_arbitration_verdict || {
      council_votes: [],
      had_e_tasar_quorum: null,
      final_ruling: null,
    },
  };

  const putWith409Retry = async (ledgerPath, commitMsg, mutateFn, initialFile, initialDoc) => {
    for (let attempt = 1; attempt <= 4; attempt += 1) {
      const currentFile =
        attempt === 1 && initialFile
          ? initialFile
          : await helpers.getRepoFile(env, hubRepo, ledgerPath, hubBranch).catch(() => ({ sha: undefined, text: "{}" }));
      const currentDoc =
        attempt === 1 && initialDoc ? initialDoc : JSON.parse(currentFile.text || "{}");
      mutateFn(currentDoc);
      try {
        await helpers.putRepoFile(
          env,
          hubRepo,
          ledgerPath,
          JSON.stringify(currentDoc, null, 2) + "\n",
          commitMsg,
          hubBranch,
          currentFile?.sha
        );
        return currentDoc;
      } catch (err) {
        const msg = String(err?.message || err || "").toLowerCase();
        if (attempt === 4 || (!msg.includes("409") && !msg.includes("does not match"))) {
          throw err;
        }
        console.warn(JSON.stringify({ component: "appeal_ledger_retry", path: ledgerPath, attempt, error: err?.message || String(err) }));
      }
    }
    return initialDoc;
  };

  await putWith409Retry(
    "ledger/accountability-appeals.json",
    `chore(appeal): record verified defense ${appealId} by @${senderLogin}`,
    (doc) => {
      doc.updated_at = nowIso;
      if (!doc.appeals || typeof doc.appeals !== "object") doc.appeals = {};
      doc.appeals[appealId] = appealRecord;
    },
    appealsFile,
    appealsDoc
  );

  // Update appeal_status on matching records in ledger/accountability-log.json
  const contestedSet = new Set(submission.incident_ids.map((id) => id.toUpperCase()));
  let updatedIncidents = 0;
  const applyIncidentUpdates = (doc) => {
    updatedIncidents = 0;
    for (const rec of doc.records || []) {
      if (contestedSet.has(String(rec.incident_id || "").toUpperCase())) {
        rec.appeal_status = APPEAL_INITIAL_STATUS;
        rec.appeal_id = appealId;
        const existingIds = Array.isArray(rec.appeal_ids) ? rec.appeal_ids : [];
        if (!existingIds.includes(appealId)) {
          rec.appeal_ids = [...existingIds, appealId];
        }
        updatedIncidents++;
      }
    }
    doc.updated_at = nowIso;
  };
  applyIncidentUpdates(accDoc);

  await putWith409Retry(
    "ledger/accountability-log.json",
    `chore(appeal): mark ${updatedIncidents} incident(s) as ${APPEAL_INITIAL_STATUS} (${appealId})`,
    (doc) => {
      if (doc !== accDoc) applyIncidentUpdates(doc);
    },
    accFile,
    accDoc
  );

  await addIssueLabels(env, helpers, repoName, issueNumber, [
    APPEAL_VERIFIED_LABEL,
    APPEAL_ARBITRATION_QUEUE_LABEL,
  ]);

  const rebuildTriggered = await triggerRebuildLedgersWorkflow(env, helpers);

  const profilePath = isValidCitizenId(finalCitizenId)
    ? `contributors/profiles/${finalCitizenId}.md`
    : `contributors/profiles/${authCheck.expectedOwnerLogin}.md`;
  const profileUrl = `https://github.com/${env.GITHUB_ORG}/${hubRepo}/blob/${hubBranch}/${profilePath}`;

  const receiptBody = [
    "### ✅ رسید ثبت دفاعیه و اعتراض رسمی احرازشده | Verified Specialist Defense Receipt",
    "",
    `- **شناسه اعتراض (Appeal ID):** \`${appealId}\``,
    `- **صاحب کارنامه احرازشده (Verified Profile Owner):** \`@${authCheck.expectedOwnerLogin}\` (GitHub ID: \`${senderId}\` · Citizen-ID: \`${finalCitizenId}\`)`,
    `- **حوادث مورد اعتراض (Contested Incidents):** ${submission.incident_ids.map((id) => `\`${id}\``).join(", ")}`,
    `- **مجموع امتیاز مورد اعتراض (Contested XP):** \`${authCheck.contestedXp} XP\``,
    `- **درخواست اصلاحی (Requested Remedy):** \`${submission.requested_remedy}\``,
    `- **وضعیت داوری (Status):** ⚖️ اعتراض مستند ثبت‌شده — در صف رسیدگی داوران هوشمند حاکمیتی (\`${APPEAL_INITIAL_STATUS}\`)`,
    `- **بازسازی کارنامه (Report Sync):** ${rebuildTriggered ? "✅ Triggered `build-science-resume.yml` (`rebuild_ledgers.py`)" : "⏳ Queued via push trigger on `ledger/**`"}`,
    `- **لینک کارنامه متخصص (Profile Report):** [مشاهده کارنامه](${profileUrl})`,
  ].join("\n");

  await postIssueComment(env, helpers, repoName, issueNumber, receiptBody);

  return {
    handled: true,
    accepted: true,
    status: "appeal_recorded",
    appeal_id: appealId,
    profile_owner_login: authCheck.expectedOwnerLogin,
    citizen_id: finalCitizenId,
    contested_xp: authCheck.contestedXp,
    incident_ids: submission.incident_ids,
    updated_incidents: updatedIncidents,
    rebuild_triggered: rebuildTriggered,
    ledger_written: true,
  };
}
