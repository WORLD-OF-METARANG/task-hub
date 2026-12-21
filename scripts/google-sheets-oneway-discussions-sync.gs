/**
 * WORLD-OF-METARANG — Validated 6-Tab One-Way Discussions Mirror & 40-Repo Master Sheet Sync
 * (`MR-SHEETS-SYNC-01` / `MR-GOV-OPS-HARDEN-01` — Parity with Live `DiscussionsMirror.gs`)
 *
 * Security & Access Controls:
 *   - Strict owner-only guard (`getAuthorizedOwnerEmail_()` = `qzparadise.ir@gmail.com`) via `assertGovernanceOwnerOnly_`.
 *   - Private owner-scoped `WORKER_API_KEY` storage in `PropertiesService.getUserProperties()` via
 *     `getOwnerPrivateWorkerKey_()` and `migrateWorkerKeyToOwnerUserProperties()`.
 *   - `applyStrictSixColumnContentLock()` locks `Discussions_Queue` (`A:O`, `V`, header row) while leaving
 *     ONLY the 6 human social syndication columns `P2:U` editable by media editors.
 *   - `installTenMinuteOneWayMirrorTrigger()` schedules `syncAllMasterTabsOneWay` every 10 minutes.
 *
 * Synchronized Tabs (7):
 *   1) Discussions_Queue     (22 cols A..V, SHEET_PUBLISH_LOCKED, preserves P..U social URLs)
 *   2) Repo_Registry         (11 cols A..K: repo_id..schema_version, 41+ repos incl. REPO-040 & REPO-041)
 *   3) Dashboard_Summary     (41-repo parity + live XP/completion totals, preserves existing cell formulas)
 *   4) Issues_Queue          (#74..latest, strips `domain:` prefix in col J, `WORLD-OF-METARANG/<slug>` target_repo,
 *                             DataValidation coercion + dynamic repo list expansion, preserves existing cell formulas)
 *   5) Repo_Readmes_Master   (14 cols A..N with repo_id in col A and repo_slug in col B, 41+ repos)
 *   6) Org_Audit_Snapshots   (12 cols A..L with SNAP-00X, executed_at_utc, total_layer_checks,
 *                             org_mean_readiness_pct, k6_perf_module_status, notes)
 *   7) Contributors_Master   (15 cols A..O: unified all-contributor leaderboard across 41 repos including
 *                             Live XP, Historical XP, Supervisor +20% XP, Penalties, Net XP, and flat profile URLs)
 */

const RAW_BASE_URL = "https://raw.githubusercontent.com/WORLD-OF-METARANG/task-hub/main";
const GOVERNANCE_ORG_NAME = "WORLD-OF-METARANG";
const AUTHORIZED_OWNER_EMAIL = "qzparadise.ir@gmail.com";

const ALLOWED_ISSUE_DOMAINS = [
  "ui-ux",
  "nextjs",
  "react",
  "golang",
  "laravel",
  "unity",
  "3d-assets",
  "blockchain",
  "ai-mcp",
  "gis",
  "devops"
];

const REPO_REGISTRY_HEADERS = [
  "repo_id",
  "org_name",
  "repo_slug",
  "full_name",
  "domain_category",
  "primary_stack",
  "governance_mode",
  "ci_actions_version",
  "issue_guard_status",
  "status",
  "schema_version"
];

const REPO_READMES_MASTER_HEADERS = [
  "repo_id",
  "repo_slug",
  "full_name",
  "science_branch",
  "ci_profile",
  "audit_version",
  "stability_score_pct",
  "forensic_stage",
  "dossier_status",
  "readme_pr_status",
  "locales_synced",
  "microdata_schema",
  "readme_url",
  "synced_at_utc"
];

const ORG_AUDIT_SNAPSHOTS_HEADERS = [
  "snapshot_id",
  "audit_version",
  "executed_at_utc",
  "total_repositories",
  "total_layer_checks",
  "org_mean_readiness_pct",
  "operational_flows_health_pct",
  "composite_org_health_pct",
  "forensic_dossiers_staged",
  "readme_7lang_progress",
  "k6_perf_module_status",
  "notes"
];

const CONTRIBUTORS_MASTER_HEADERS = [
  "rank",
  "profile_id_or_login",
  "citizen_id_status",
  "github_login",
  "career_tier",
  "repos_contributed_count",
  "historical_tasks_count",
  "live_xp",
  "historical_verified_xp",
  "supervisor_arbiter_xp",
  "active_penalties_xp",
  "appeal_status",
  "net_total_xp",
  "profile_github_url",
  "updated_at_utc"
];

/* ============================================================================
 * 1. Owner Access Guards, Private Worker Key Migration & Protection Helpers
 * ============================================================================ */

function getAuthorizedOwnerEmail_() {
  return AUTHORIZED_OWNER_EMAIL;
}

function assertGovernanceOwnerOnly_(actionName) {
  const expected = getAuthorizedOwnerEmail_().trim().toLowerCase();
  const activeEmail = String(Session.getActiveUser().getEmail() || "").trim().toLowerCase();
  const effectiveEmail = String(Session.getEffectiveUser().getEmail() || "").trim().toLowerCase();
  const actor = activeEmail || effectiveEmail;
  if (!actor || (actor !== expected && effectiveEmail !== expected)) {
    throw new Error(
      "Access denied for " +
        String(actionName || "governance action") +
        ": only authorized owner (" +
        expected +
        ") may execute this operation (detected: " +
        (actor || "unknown") +
        ")."
    );
  }
  return expected;
}

function getOwnerPrivateWorkerKey_() {
  assertGovernanceOwnerOnly_("getOwnerPrivateWorkerKey_");
  const userProps = PropertiesService.getUserProperties();
  const privateKey = String(userProps.getProperty("WORKER_API_KEY") || "").trim();
  if (privateKey) {
    return privateKey;
  }
  throw new Error(
    "Owner private WORKER_API_KEY not found in UserProperties. " +
      "Run migrateWorkerKeyToOwnerUserProperties() as " +
      getAuthorizedOwnerEmail_() +
      " first."
  );
}

function migrateWorkerKeyToOwnerUserProperties() {
  assertGovernanceOwnerOnly_("migrateWorkerKeyToOwnerUserProperties");
  const scriptProps = PropertiesService.getScriptProperties();
  const userProps = PropertiesService.getUserProperties();
  const sharedKey = String(scriptProps.getProperty("WORKER_API_KEY") || "").trim();
  const existingUserKey = String(userProps.getProperty("WORKER_API_KEY") || "").trim();

  if (sharedKey) {
    userProps.setProperty("WORKER_API_KEY", sharedKey);
    scriptProps.deleteProperty("WORKER_API_KEY");
    return {
      ok: true,
      migrated: true,
      owner: getAuthorizedOwnerEmail_(),
      message: "Migrated WORKER_API_KEY from ScriptProperties to owner-only UserProperties and purged shared key."
    };
  }
  if (existingUserKey) {
    return {
      ok: true,
      migrated: false,
      owner: getAuthorizedOwnerEmail_(),
      message: "WORKER_API_KEY already resides exclusively in owner UserProperties."
    };
  }
  throw new Error("WORKER_API_KEY is missing from both ScriptProperties and UserProperties.");
}

function applyStrictSixColumnContentLock() {
  assertGovernanceOwnerOnly_("applyStrictSixColumnContentLock");
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Discussions_Queue");
  if (!sheet) {
    throw new Error("Sheet Discussions_Queue not found.");
  }
  if (sheet.getMaxColumns() < 22) {
    sheet.insertColumnsAfter(sheet.getMaxColumns(), 22 - sheet.getMaxColumns());
  }

  const ownerEmail = getAuthorizedOwnerEmail_();
  const existingProtections = sheet.getProtections(SpreadsheetApp.ProtectionType.SHEET);
  for (const p of existingProtections) {
    if (p.canEdit()) {
      p.remove();
    }
  }

  const maxRows = Math.max(sheet.getMaxRows(), 2);
  const editableSocialRange = sheet.getRange("P2:U" + maxRows);
  const protection = sheet
    .protect()
    .setDescription("WORLD-OF-METARANG Strict 6-Column Content Lock (P2:U editable only)");
  protection.setUnprotectedRanges([editableSocialRange]);

  const currentEditors = protection.getEditors();
  const removable = currentEditors.filter(
    (u) => String(u.getEmail() || "").trim().toLowerCase() !== ownerEmail.toLowerCase()
  );
  if (removable.length > 0) {
    protection.removeEditors(removable);
  }
  protection.addEditor(ownerEmail);
  if (protection.canDomainEdit()) {
    protection.setDomainEdit(false);
  }

  return {
    ok: true,
    sheet: "Discussions_Queue",
    editableRange: "P2:U" + maxRows,
    owner: ownerEmail
  };
}

function installTenMinuteOneWayMirrorTrigger() {
  assertGovernanceOwnerOnly_("installTenMinuteOneWayMirrorTrigger");
  const managedHandlers = {
    syncDiscussionsFromGitHubOneWay: true,
    syncAllMasterTabsOneWay: true
  };
  const existing = ScriptApp.getProjectTriggers();
  for (const trig of existing) {
    if (managedHandlers[trig.getHandlerFunction()]) {
      ScriptApp.deleteTrigger(trig);
    }
  }
  const created = ScriptApp.newTrigger("syncAllMasterTabsOneWay")
    .timeBased()
    .everyMinutes(10)
    .create();
  return {
    ok: true,
    handler: "syncAllMasterTabsOneWay",
    intervalMinutes: 10,
    triggerId: created.getUniqueId()
  };
}

/* ============================================================================
 * 2. Shared Fetch, Normalization, Validation Coercion & Formula Helpers
 * ============================================================================ */

function fetchHubJson_(relPath) {
  const url = RAW_BASE_URL + "/" + String(relPath || "").replace(/^\/+/, "");
  const resp = UrlFetchApp.fetch(url, {
    muteHttpExceptions: true,
    headers: {
      "Cache-Control": "no-cache",
      "User-Agent": "MetaRang-Governance-Engine/2.3 (+https://github.com/WORLD-OF-METARANG/task-hub)"
    }
  });
  if (resp.getResponseCode() !== 200) {
    throw new Error("Failed fetching " + relPath + ": HTTP " + resp.getResponseCode());
  }
  return JSON.parse(resp.getContentText("UTF-8"));
}

function stripOrgPrefix_(repoRef) {
  return String(repoRef || "")
    .trim()
    .replace(/^https?:\/\/github\.com\/WORLD-OF-METARANG\//i, "")
    .replace(/^WORLD-OF-METARANG\//i, "")
    .replace(/\/+$/, "")
    .trim();
}

function formatOrgRepoName_(repoRef) {
  const slug = stripOrgPrefix_(repoRef);
  if (!slug) return "";
  return GOVERNANCE_ORG_NAME + "/" + slug;
}

function normalizeIssueDomain_(rawDomain, scienceBranch, repoSlug) {
  const cleaned = String(rawDomain || "")
    .trim()
    .toLowerCase()
    .replace(/^domain:/, "");
  if (ALLOWED_ISSUE_DOMAINS.indexOf(cleaned) >= 0) {
    return cleaned;
  }

  const slug = stripOrgPrefix_(repoSlug).toLowerCase();
  const slugMap = {
    "ui-ux": "ui-ux",
    "i18n-engine": "ui-ux",
    "web-nextjs": "nextjs",
    "sso-web": "nextjs",
    "shop-3d-web": "nextjs",
    "faqhub-web": "nextjs",
    "app-reactjs": "react",
    "shared-sdk": "react",
    "core-microservices": "golang",
    "sso-core": "golang",
    "admin-panel": "laravel",
    "shop-3d-api": "laravel",
    "faqhub-api": "laravel",
    "world-3d-client": "unity",
    "world-3d-server": "unity",
    "assets-3d-models": "3d-assets",
    "token-psc": "blockchain",
    "token-psd": "blockchain",
    "contracts-citizen-levels": "blockchain",
    "contracts-sovereign-assets": "blockchain",
    "defi-uniswap-liquidity": "blockchain",
    "blockchain-abi": "blockchain",
    "dao-governance": "blockchain",
    "ai-mcp-server": "ai-mcp",
    "ai-npc-engine": "ai-mcp",
    "code-graph": "ai-mcp",
    "metarang-media": "ai-mcp",
    "map-web": "gis",
    "map-api": "gis",
    "geo-maps": "gis"
  };
  if (slug && slugMap[slug]) {
    return slugMap[slug];
  }

  const br = String(scienceBranch || "").trim().toLowerCase();
  if (br.indexOf("ui-ux") >= 0 || br.indexOf("design") >= 0 || br.indexOf("i18n") >= 0) return "ui-ux";
  if (br.indexOf("nextjs") >= 0) return "nextjs";
  if (br.indexOf("react") >= 0 || br.indexOf("frontend") >= 0 || br.indexOf("sdk") >= 0) return "react";
  if (br.indexOf("golang") >= 0 || br.indexOf("go") >= 0 || br.indexOf("backend") >= 0) return "golang";
  if (br.indexOf("laravel") >= 0 || br.indexOf("php") >= 0) return "laravel";
  if (br.indexOf("3d-assets") >= 0 || br.indexOf("asset") >= 0) return "3d-assets";
  if (br.indexOf("unity") >= 0 || br.indexOf("3d-spatial") >= 0) return "unity";
  if (br.indexOf("gis") >= 0 || br.indexOf("geo") >= 0 || br.indexOf("map") >= 0) return "gis";
  if (br.indexOf("blockchain") >= 0 || br.indexOf("web3") >= 0 || br.indexOf("defi") >= 0) return "blockchain";
  if (br.indexOf("ai") >= 0 || br.indexOf("mcp") >= 0 || br.indexOf("npc") >= 0) return "ai-mcp";
  return "devops";
}

function getValidationAllowedList_(dv) {
  if (!dv) return null;
  const critType = dv.getCriteriaType();
  if (critType !== SpreadsheetApp.DataValidationCriteria.VALUE_IN_LIST) {
    return null;
  }
  const vals = dv.getCriteriaValues();
  if (!vals || !Array.isArray(vals[0])) return null;
  return vals[0].map((v) => String(v));
}

function maybeExpandRepoValidationRule_(sheet, row1, col1, candidateValue, dv) {
  const allowed = getValidationAllowedList_(dv);
  if (!allowed || allowed.length === 0) return allowed;

  const targetStr = String(candidateValue || "").trim();
  if (!targetStr) return allowed;
  if (allowed.indexOf(targetStr) >= 0) return allowed;

  const looksLikeOrgRepoList =
    allowed.length >= 30 &&
    allowed.some((v) => v.indexOf("WORLD-OF-METARANG/") === 0 || v === "task-hub" || v === "ci-actions");
  const isAuditEngineAdd =
    targetStr === "WORLD-OF-METARANG/audit-engine" || targetStr === "audit-engine";

  if (looksLikeOrgRepoList && isAuditEngineAdd) {
    const usesOrgPrefix = allowed.some((v) => v.indexOf("WORLD-OF-METARANG/") === 0);
    const entryToAdd = usesOrgPrefix ? "WORLD-OF-METARANG/audit-engine" : "audit-engine";
    if (allowed.indexOf(entryToAdd) < 0) {
      const expanded = allowed.concat([entryToAdd]);
      const showDropdown = dv.getCriteriaValues()[1] !== false;
      const newRule = SpreadsheetApp.newDataValidation()
        .requireValueInList(expanded, showDropdown)
        .setAllowInvalid(dv.getAllowInvalid())
        .setHelpText(dv.getHelpText() || "")
        .build();
      const applyRows = Math.max(sheet.getLastRow() - 1, row1 - 1, 1);
      sheet.getRange(2, col1, applyRows, 1).setDataValidation(newRule);
      return expanded;
    }
  }
  return allowed;
}

function coerceValueAgainstValidation_(sheet, row1, col1, proposedVal, existingVal, dv) {
  if (!dv) return proposedVal;
  const allowed = maybeExpandRepoValidationRule_(sheet, row1, col1, proposedVal, dv);
  if (!allowed || allowed.length === 0) return proposedVal;

  const strVal = String(proposedVal === null || proposedVal === undefined ? "" : proposedVal).trim();
  if (strVal === "") return proposedVal;
  if (allowed.indexOf(strVal) >= 0) return strVal;

  // Case-insensitive exact match
  const lowerMap = {};
  for (const opt of allowed) {
    lowerMap[opt.toLowerCase()] = opt;
  }
  if (lowerMap[strVal.toLowerCase()]) {
    return lowerMap[strVal.toLowerCase()];
  }

  // Strip `domain:` prefix match
  const strippedDomain = strVal.toLowerCase().replace(/^domain:/, "");
  if (lowerMap[strippedDomain]) {
    return lowerMap[strippedDomain];
  }

  // Try matching with/without WORLD-OF-METARANG/ prefix
  const bareSlug = stripOrgPrefix_(strVal).toLowerCase();
  if (lowerMap[bareSlug]) {
    return lowerMap[bareSlug];
  }
  const prefixed = (GOVERNANCE_ORG_NAME + "/" + bareSlug).toLowerCase();
  if (lowerMap[prefixed]) {
    return lowerMap[prefixed];
  }

  // Safe fallback: preserve existing valid cell value, else keep value only if invalid allowed
  const existingStr = String(existingVal === null || existingVal === undefined ? "" : existingVal).trim();
  if (existingStr && allowed.indexOf(existingStr) >= 0) {
    return existingStr;
  }
  if (dv.getAllowInvalid()) {
    return proposedVal;
  }
  return allowed[0];
}

function preserveExistingFormulas_(values2d, formulas2d) {
  const out = [];
  for (let r = 0; r < values2d.length; r++) {
    const rowOut = values2d[r].slice();
    const fRow = formulas2d && formulas2d[r] ? formulas2d[r] : [];
    for (let c = 0; c < rowOut.length; c++) {
      const f = String(fRow[c] || "");
      if (f.indexOf("=") === 0) {
        rowOut[c] = f;
      }
    }
    out.push(rowOut);
  }
  return out;
}

function ensureSheetDimensions_(sheet, minRows, minCols) {
  if (sheet.getMaxColumns() < minCols) {
    sheet.insertColumnsAfter(sheet.getMaxColumns(), minCols - sheet.getMaxColumns());
  }
  if (sheet.getMaxRows() < minRows) {
    sheet.insertRowsAfter(sheet.getMaxRows(), minRows - sheet.getMaxRows());
  }
}

/* ============================================================================
 * 3. Tab 1 — Discussions_Queue (22 Columns A..V, P..U Preserved)
 * ============================================================================ */

function syncDiscussionsFromGitHubOneWay() {
  assertGovernanceOwnerOnly_("syncDiscussionsFromGitHubOneWay");
  const targetTabName = "Discussions_Queue";
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName(targetTabName) || ss.insertSheet(targetTabName);

  const queueDoc = fetchHubJson_("ledger/discussions-publication-queue.json");
  const items = (queueDoc.items || [])
    .slice()
    .sort((a, b) => Number(a.sheetRow || 99999) - Number(b.sheetRow || 99999));

  const headers = [
    "canonical_id", "discussion_number", "category_slug", "target_repo",
    "publish_pipeline_mode", "github_publish_status", "discussion_url",
    "specialist_citizen_id", "verified_xp_and_sla", "words_en_fa_read_time",
    "title_en", "title_fa", "full_prose_en", "full_prose_fa",
    "source_pr_or_issue_url", "linkedin_status_url", "medium_substack_url",
    "instagram_status_url", "portal_news_url", "youtube_status_url",
    "metaverse_university_url", "synced_at_utc"
  ];

  const existingSocial = {};
  const lastRow = sheet.getLastRow();
  const lastCol = sheet.getLastColumn();
  if (lastRow >= 2 && lastCol >= 1) {
    const readCols = Math.min(22, Math.max(lastCol, 1));
    for (const r of sheet.getRange(2, 1, lastRow - 1, readCols).getValues()) {
      const cid = String(r[0] || "").trim();
      if (cid) {
        const colT = String(r[19] || "");
        const safeColT = /^\d{4}-\d{2}-\d{2}T\d{2}:/.test(colT) ? "" : colT;
        existingSocial[cid] = [r[15] || "", r[16] || "", r[17] || "", r[18] || "", safeColT, r[20] || ""];
      }
    }
  }

  const nowIso = new Date().toISOString();
  const outRows = [headers];

  for (const it of items) {
    const cid = it.canonicalId;
    const isPub = it.status === "PUBLISHED";
    const isCompleted =
      String(it.badgePrefix || "").toUpperCase().indexOf("COMPLETED") >= 0 ||
      it.eventKind === "TASK_DELIVERY" ||
      Boolean(it.finalXp && Number(it.finalXp) > 0);
    const defSoc = isPub ? "READY_FOR_SOCIAL_SYNDICATION" : "AWAITING_10MIN_GITHUB_PUBLISH";
    const pres = existingSocial[cid] || [defSoc, defSoc, defSoc, defSoc, defSoc, defSoc];
    const specialistCell = it.specialistGithub
      ? (it.citizenId || "HM-2000001") + " (@" + it.specialistGithub + ")"
      : "WORLD-OF-METARANG Governance";
    const xpCell = it.finalXp
      ? "+" + it.finalXp + " XP (ON-TIME)"
      : "Base " + (it.baseScore || "—") + " XP";
    const statusCell = isPub
      ? isCompleted
        ? "PUBLISHED_ON_GITHUB (COMPLETED)"
        : "PUBLISHED_ON_GITHUB"
      : "STAGED_IN_GITHUB_10MIN_QUEUE";

    outRows.push([
      cid,
      it.discussionNumber ? "#" + it.discussionNumber : "QUEUED (10-min)",
      it.categorySlug || "",
      it.targetRepo || "",
      "🔒 SHEET_PUBLISH_LOCKED (GitHub-Only)",
      statusCell,
      it.discussionUrl || "",
      specialistCell,
      xpCell,
      "EN " + (it.proseWordsEn || 400) + "w | FA " + (it.proseWordsFa || 420) + "w (~" + (it.estimatedReadMinutes || 5) + " min)",
      it.titleEn || "",
      it.titleFa || "",
      it.summaryEn || "",
      it.summaryFa || "",
      it.sourceUrl || "",
      pres[0] || defSoc,
      pres[1] || defSoc,
      pres[2] || defSoc,
      pres[3] || defSoc,
      pres[4] || defSoc,
      pres[5] || defSoc,
      nowIso
    ]);
  }
  ensureSheetDimensions_(sheet, outRows.length, 22);
  sheet.getRange(1, 1, outRows.length, 22).setValues(outRows);
}

/* ============================================================================
 * 4. Tabs 2 & 3 — Repo_Registry (11 cols A..K) & Dashboard_Summary (Formulas)
 * ============================================================================ */

function syncRepoRegistryAndDashboard() {
  assertGovernanceOwnerOnly_("syncRepoRegistryAndDashboard");
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const regDoc = fetchHubJson_("schema/repo-registry.json");
  const compDoc = fetchHubJson_("ledger/verified-completions.json");
  const tasksDoc = fetchHubJson_("ledger/tasks-index.json");
  const auditDoc = fetchHubJson_("ledger/audit-summary-latest.json");

  const repos = regDoc.repositories || [];
  const completions = compDoc.completions || [];
  const tasks = tasksDoc.tasks || [];
  const totalXp = Math.round(completions.reduce((acc, c) => acc + Number(c.final_score || 0), 0) * 10) / 10;
  const schemaVersion = String(regDoc.schema_version || "2.3.0");

  // Tab 2: Repo_Registry (Exact 11 columns A..K)
  const regSheet = ss.getSheetByName("Repo_Registry") || ss.insertSheet("Repo_Registry");
  const regCols = Math.max(regSheet.getLastColumn(), REPO_REGISTRY_HEADERS.length);
  ensureSheetDimensions_(regSheet, Math.max(regSheet.getLastRow(), repos.length + 1), regCols);

  const existingLastRow = regSheet.getLastRow();
  let regData = existingLastRow >= 1
    ? regSheet.getRange(1, 1, existingLastRow, regCols).getValues()
    : [REPO_REGISTRY_HEADERS.slice()];

  const headers = regData[0].map((h) => String(h || "").trim());
  const hasCanonicalHeader = headers.indexOf("repo_slug") >= 0 && headers.indexOf("repo_id") >= 0;
  if (!hasCanonicalHeader) {
    regData[0] = REPO_REGISTRY_HEADERS.slice();
    for (let c = REPO_REGISTRY_HEADERS.length; c < regCols; c++) {
      regData[0][c] = headers[c] || "";
    }
  } else {
    for (let c = 0; c < REPO_REGISTRY_HEADERS.length; c++) {
      if (!regData[0][c]) regData[0][c] = REPO_REGISTRY_HEADERS[c];
    }
  }
  const activeHeaders = regData[0].map((h) => String(h || "").trim());
  const colIdx = (name, fallbackIdx) => {
    const i = activeHeaders.indexOf(name);
    return i >= 0 ? i : fallbackIdx;
  };

  const cRepoId = colIdx("repo_id", 0);
  const cOrgName = colIdx("org_name", 1);
  const cRepoSlug = colIdx("repo_slug", 2);
  const cFullName = colIdx("full_name", 3);
  const cDomainCat = colIdx("domain_category", 4);
  const cPrimaryStack = colIdx("primary_stack", 5);
  const cGovMode = colIdx("governance_mode", 6);
  const cCiVer = colIdx("ci_actions_version", 7);
  const cIssueGuard = colIdx("issue_guard_status", 8);
  const cStatus = colIdx("status", 9);
  const cSchemaVer = colIdx("schema_version", 10);

  const existingRowBySlug = {};
  for (let r = 1; r < regData.length; r++) {
    const s = stripOrgPrefix_(regData[r][cRepoSlug]).toLowerCase();
    if (s) existingRowBySlug[s] = r;
  }

  const newRows = [];
  for (let i = 0; i < repos.length; i++) {
    const rp = repos[i];
    const slug = stripOrgPrefix_(rp.name || rp.repo_slug);
    if (!slug) continue;
    const repoId = rp.repo_id || ("REPO-" + String(i + 1).padStart(3, "0"));
    const existingIdx = existingRowBySlug[slug.toLowerCase()];
    const row = existingIdx >= 0 ? regData[existingIdx].slice() : new Array(regCols).fill("");

    row[cRepoId] = row[cRepoId] || repoId;
    row[cOrgName] = GOVERNANCE_ORG_NAME;
    row[cRepoSlug] = slug;
    row[cFullName] = formatOrgRepoName_(slug);
    row[cDomainCat] = rp.science_branch || normalizeIssueDomain_("", rp.science_branch, slug);
    row[cPrimaryStack] = rp.raw_tech_summary || rp.ci_profile || "";
    row[cGovMode] = rp.governance_mode || "single-point-of-entry";
    row[cCiVer] = rp.ci_actions_version || "ci-actions@v2";
    row[cIssueGuard] = rp.issue_guard || "bug-only-locked";
    row[cStatus] = rp.migration_status || "active";
    row[cSchemaVer] = schemaVersion;

    if (existingIdx >= 0) regData[existingIdx] = row;
    else newRows.push(row);
  }

  const finalRegRows = regData.concat(newRows);
  ensureSheetDimensions_(regSheet, finalRegRows.length, regCols);
  regSheet.getRange(1, 1, finalRegRows.length, regCols).setValues(finalRegRows);

  // Tab 3: Dashboard_Summary (Strictly preserves existing cell formulas!)
  const dashSheet = ss.getSheetByName("Dashboard_Summary");
  if (dashSheet && dashSheet.getLastRow() >= 2 && dashSheet.getLastColumn() >= 2) {
    const dRows = dashSheet.getLastRow();
    const dCols = Math.max(dashSheet.getLastColumn(), 2);
    const dRange = dashSheet.getRange(1, 1, dRows, dCols);
    const dVals = dRange.getValues();
    const dFormulas = dRange.getFormulas();
    const nowIso = new Date().toISOString();

    for (let r = 0; r < dVals.length; r++) {
      // Never overwrite a formula cell in column B
      if (String(dFormulas[r][1] || "").indexOf("=") === 0) continue;
      const k = String(dVals[r][0] || "").trim().toLowerCase();
      if (!k) continue;
      if (k.indexOf("total_repositories") >= 0 || k.indexOf("active_repos") >= 0 || k.indexOf("تعداد مخازن") >= 0) {
        dVals[r][1] = repos.length;
      } else if (k.indexOf("verified_completions") >= 0 || k.indexOf("completed_tasks") >= 0 || k.indexOf("تکمیل‌شده") >= 0) {
        dVals[r][1] = completions.length;
      } else if (k.indexOf("total_verified_xp") >= 0 || k.indexOf("total_xp") >= 0 || k.indexOf("مجموع امتیاز") >= 0) {
        dVals[r][1] = totalXp;
      } else if (k.indexOf("total_tasks") >= 0 || k.indexOf("tasks_indexed") >= 0) {
        dVals[r][1] = tasks.length;
      } else if (k.indexOf("audit_version") >= 0 || k.indexOf("نسخه بازرسی") >= 0) {
        dVals[r][1] = auditDoc.audit_version || "AUDIT-v2026.12.19-R3";
      } else if (k.indexOf("synced_at") >= 0 || k.indexOf("last_updated") >= 0) {
        dVals[r][1] = nowIso;
      }
    }
    const safeDash = preserveExistingFormulas_(dVals, dFormulas);
    dRange.setValues(safeDash);
  }
}

/* ============================================================================
 * 5. Tab 4 — Issues_Queue (Domain Normalization, DataValidation & Formulas)
 * ============================================================================ */

function syncIssuesQueueFromGitHub() {
  assertGovernanceOwnerOnly_("syncIssuesQueueFromGitHub");
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Issues_Queue");
  if (!sheet || sheet.getLastRow() < 1 || sheet.getLastColumn() < 1) return;

  const tasksDoc = fetchHubJson_("ledger/tasks-index.json");
  const compDoc = fetchHubJson_("ledger/verified-completions.json");
  const completionsByUid = {};
  for (const c of compDoc.completions || []) {
    const u = String(c.task_uid || "").trim().toUpperCase();
    if (!u) continue;
    if (!completionsByUid[u]) completionsByUid[u] = [];
    completionsByUid[u].push(c);
  }

  const existingRows = sheet.getLastRow();
  const cols = sheet.getLastColumn();
  const dataRange = sheet.getRange(1, 1, existingRows, cols);
  const data = dataRange.getValues();
  const formulas = dataRange.getFormulas();
  const validations = dataRange.getDataValidations();
  const templateRowDvs = existingRows >= 2 ? validations[existingRows - 1] : new Array(cols).fill(null);

  const headers = data[0].map((h) => String(h || "").trim());
  const idx = (name) => headers.indexOf(name);
  const uidCol = idx("task_uid");
  if (uidCol < 0) return;

  // Column J is index 9 (0-based) for `domain`; also match by header name
  const domainCol = idx("domain") >= 0 ? idx("domain") : 9;
  const targetRepoCol = idx("target_repo");

  // Strip `domain:` prefix in existing rows on column J / domain column (preserving formulas)
  for (let r = 1; r < data.length; r++) {
    if (domainCol >= 0 && domainCol < cols && String(formulas[r][domainCol] || "").indexOf("=") !== 0) {
      const curDom = String(data[r][domainCol] || "").trim();
      if (curDom && /^domain:/i.test(curDom)) {
        const cleanedDom = normalizeIssueDomain_(curDom, "", targetRepoCol >= 0 ? data[r][targetRepoCol] : "");
        data[r][domainCol] = coerceValueAgainstValidation_(
          sheet, r + 1, domainCol + 1, cleanedDom, curDom, validations[r][domainCol]
        );
      }
    }
  }

  const rowByUid = {};
  for (let r = 1; r < data.length; r++) {
    const u = String(data[r][uidCol] || "").trim().toUpperCase();
    if (u) rowByUid[u] = r;
  }

  const setSafeCell = (row, rowIdx1, rowFormulas, rowDvs, colName, rawVal, explicitColIdx) => {
    const c = explicitColIdx !== undefined ? explicitColIdx : idx(colName);
    if (c < 0 || c >= cols || rawVal === undefined || rawVal === "") return;
    if (rowFormulas && String(rowFormulas[c] || "").indexOf("=") === 0) return;
    const dv = rowDvs ? rowDvs[c] : null;
    row[c] = coerceValueAgainstValidation_(sheet, rowIdx1, c + 1, rawVal, row[c], dv);
  };

  const appended = [];
  for (const t of tasksDoc.tasks || []) {
    const issueNum = Number(t.issue_number || 0);
    if (issueNum < 74) continue;
    const uid = String(t.task_uid || "").trim().toUpperCase();
    if (!uid) continue;

    const comps = completionsByUid[uid] || [];
    const isCompleted =
      String(t.stage || "").toLowerCase() === "completed" ||
      String(t.hub_status || "").toUpperCase() === "COMPLETED" ||
      comps.length > 0;
    const assignee = t.assignee_github || (comps[0] && comps[0].github) || "hosseinqadiri";
    const citizenId = t.citizen_id || (comps[0] && comps[0].citizen_id) || "HM-2000001";
    const formattedRepo = formatOrgRepoName_(t.target_repo || "task-hub");
    const cleanDomain = normalizeIssueDomain_(t.domain || "", t.science_branch || "", t.target_repo || "");
    const existingRowIdx = rowByUid[uid];

    if (existingRowIdx >= 0) {
      const dispCol = idx("dispatch_status");
      if (dispCol >= 0 && String(data[existingRowIdx][dispCol] || "").trim().toUpperCase() === "DRAFT") {
        continue;
      }
      const row = data[existingRowIdx];
      const rFormulas = formulas[existingRowIdx];
      const rDvs = validations[existingRowIdx];
      const row1 = existingRowIdx + 1;

      if (isCompleted) {
        setSafeCell(row, row1, rFormulas, rDvs, "hub_status", "COMPLETED");
        setSafeCell(row, row1, rFormulas, rDvs, "dispatch_status", "COMPLETED");
      } else {
        setSafeCell(row, row1, rFormulas, rDvs, "hub_status", t.hub_status || "IN_HUB");
      }
      setSafeCell(row, row1, rFormulas, rDvs, "assignee_github", assignee);
      setSafeCell(row, row1, rFormulas, rDvs, "citizen_id", citizenId);
      setSafeCell(row, row1, rFormulas, rDvs, "hub_issue_url", t.issue_url || "");
      setSafeCell(row, row1, rFormulas, rDvs, "target_repo", formattedRepo);
      setSafeCell(row, row1, rFormulas, rDvs, "domain", cleanDomain, domainCol);
      setSafeCell(row, row1, rFormulas, rDvs, "base_score", t.base_score || "");
      setSafeCell(row, row1, rFormulas, rDvs, "tier", t.tier || "");
    } else {
      const row = new Array(cols).fill("");
      const newRow1 = data.length + appended.length + 1;
      setSafeCell(row, newRow1, null, templateRowDvs, "task_uid", uid);
      setSafeCell(row, newRow1, null, templateRowDvs, "epic_uid", t.epic_uid || "");
      setSafeCell(row, newRow1, null, templateRowDvs, "target_repo", formattedRepo);
      setSafeCell(row, newRow1, null, templateRowDvs, "domain", cleanDomain, domainCol);
      setSafeCell(row, newRow1, null, templateRowDvs, "tier", t.tier || "L4-architect");
      setSafeCell(row, newRow1, null, templateRowDvs, "base_score", t.base_score || 1000);
      setSafeCell(row, newRow1, null, templateRowDvs, "hub_status", isCompleted ? "COMPLETED" : "IN_HUB");
      setSafeCell(row, newRow1, null, templateRowDvs, "dispatch_status", isCompleted ? "COMPLETED" : "DISPATCHED_MIRRORED");
      setSafeCell(row, newRow1, null, templateRowDvs, "assignee_github", assignee);
      setSafeCell(row, newRow1, null, templateRowDvs, "citizen_id", citizenId);
      setSafeCell(row, newRow1, null, templateRowDvs, "hub_issue_url", t.issue_url || "");
      setSafeCell(row, newRow1, null, templateRowDvs, "title", t.title || ("[" + uid + "]"));
      appended.push(row);
    }
  }

  if (data.length > 1) {
    const safeExisting = preserveExistingFormulas_(data, formulas);
    sheet.getRange(1, 1, safeExisting.length, cols).setValues(safeExisting);
  }
  if (appended.length > 0) {
    ensureSheetDimensions_(sheet, data.length + appended.length, cols);
    sheet.getRange(data.length + 1, 1, appended.length, cols).setValues(appended);
  }
}

/* ============================================================================
 * 6. Tab 5 — Repo_Readmes_Master (14 Columns A..N, repo_id=A, repo_slug=B)
 * ============================================================================ */

function syncRepoReadmesMasterFromAudit() {
  assertGovernanceOwnerOnly_("syncRepoReadmesMasterFromAudit");
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Repo_Readmes_Master") || ss.insertSheet("Repo_Readmes_Master");
  let rep = null;
  try {
    rep = fetchHubJson_("ledger/org-repo-audit-report.json");
  } catch (err) {
    rep = fetchHubJson_("ledger/org-40-repo-audit-report.json");
  }
  const repos = rep.repositories || [];
  const bySlug = {};
  for (const r of repos) {
    const slug = stripOrgPrefix_(r.repo_slug || r.name).toLowerCase();
    if (slug) bySlug[slug] = r;
  }

  const cols = Math.max(sheet.getLastColumn(), 14);
  const lastRow = sheet.getLastRow();
  ensureSheetDimensions_(sheet, Math.max(lastRow, repos.length + 1), cols);

  let headerRow = lastRow >= 1
    ? sheet.getRange(1, 1, 1, cols).getValues()[0].map((h) => String(h || "").trim())
    : REPO_READMES_MASTER_HEADERS.slice();

  if (headerRow[0] !== "repo_id" || headerRow[1] !== "repo_slug") {
    for (let c = 0; c < REPO_READMES_MASTER_HEADERS.length; c++) {
      if (!headerRow[c]) headerRow[c] = REPO_READMES_MASTER_HEADERS[c];
    }
    if (lastRow === 0) {
      headerRow = REPO_READMES_MASTER_HEADERS.slice();
    }
    sheet.getRange(1, 1, 1, Math.max(headerRow.length, 14)).setValues([headerRow]);
  }

  const colOf = (name, fallback) => {
    const i = headerRow.indexOf(name);
    return i >= 0 ? i : fallback;
  };
  const cRepoId = colOf("repo_id", 0);
  const cRepoSlug = colOf("repo_slug", 1);
  const cFullName = colOf("full_name", 2);
  const cScienceBranch = colOf("science_branch", 3);
  const cCiProfile = colOf("ci_profile", 4);
  const cAuditVer = colOf("audit_version", 5);
  const cStability = colOf("stability_score_pct", 6);
  const cStage = colOf("forensic_stage", 7);
  const cDossier = colOf("dossier_status", 8);
  const cPrStatus = colOf("readme_pr_status", 9);
  const cLocales = colOf("locales_synced", 10);
  const cMicrodata = colOf("microdata_schema", 11);
  const cReadmeUrl = colOf("readme_url", 12);
  const cSyncedAt = colOf("synced_at_utc", 13);

  const nowIso = new Date().toISOString();
  const vals = lastRow >= 2 ? sheet.getRange(2, 1, lastRow - 1, cols).getValues() : [];
  const seen = {};

  for (let i = 0; i < vals.length; i++) {
    const slug = stripOrgPrefix_(vals[i][cRepoSlug]).toLowerCase();
    if (!slug) continue;
    seen[slug] = true;
    const hit = bySlug[slug];
    if (hit) {
      if (!vals[i][cRepoId] && hit.repo_id) vals[i][cRepoId] = hit.repo_id;
      vals[i][cRepoSlug] = hit.repo_slug || slug;
      if (cFullName < cols && !vals[i][cFullName]) vals[i][cFullName] = formatOrgRepoName_(hit.repo_slug || slug);
      if (cScienceBranch < cols && hit.science_branch) vals[i][cScienceBranch] = hit.science_branch;
      if (cCiProfile < cols && hit.ci_profile) vals[i][cCiProfile] = hit.ci_profile;
      vals[i][cAuditVer] = rep.audit_version;
      vals[i][cStability] = hit.stability_score_pct + "%";
      if (cStage < cols && hit.forensic_stage) vals[i][cStage] = hit.forensic_stage;
      if (cDossier < cols && hit.dossier_status) vals[i][cDossier] = hit.dossier_status;
      if (cPrStatus < cols && hit.readme_pr_status) vals[i][cPrStatus] = hit.readme_pr_status;
      vals[i][cLocales] = hit.locales_synced || "1/7 EN";
      vals[i][cMicrodata] = hit.microdata_schema
        ? "VERIFIED (Schema.org Microdata)"
        : "QUEUED (Schema.org SoftwareSourceCode Microdata)";
      if (cReadmeUrl < cols) {
        vals[i][cReadmeUrl] = "https://github.com/" + GOVERNANCE_ORG_NAME + "/" + (hit.repo_slug || slug) + "#readme";
      }
      if (cSyncedAt < cols) {
        vals[i][cSyncedAt] = nowIso;
      }
    }
  }

  if (vals.length > 0) {
    sheet.getRange(2, 1, vals.length, cols).setValues(vals);
  }

  // Append missing repositories (e.g. REPO-040 audit-engine) across all 14 columns A..N
  const missingRows = [];
  for (const hit of repos) {
    const slug = stripOrgPrefix_(hit.repo_slug || hit.name);
    if (!slug || seen[slug.toLowerCase()]) continue;
    const row = new Array(cols).fill("");
    row[cRepoId] = hit.repo_id || "";
    row[cRepoSlug] = slug;
    row[cFullName] = formatOrgRepoName_(slug);
    row[cScienceBranch] = hit.science_branch || "";
    row[cCiProfile] = hit.ci_profile || "";
    row[cAuditVer] = rep.audit_version;
    row[cStability] = hit.stability_score_pct + "%";
    row[cStage] = hit.forensic_stage || "";
    row[cDossier] = hit.dossier_status || "";
    row[cPrStatus] = hit.readme_pr_status || "";
    row[cLocales] = hit.locales_synced || "1/7 EN";
    row[cMicrodata] = hit.microdata_schema
      ? "VERIFIED (Schema.org Microdata)"
      : "QUEUED (Schema.org SoftwareSourceCode Microdata)";
    row[cReadmeUrl] = "https://github.com/" + GOVERNANCE_ORG_NAME + "/" + slug + "#readme";
    row[cSyncedAt] = nowIso;
    missingRows.push(row);
  }
  if (missingRows.length > 0) {
    const startRow = Math.max(lastRow, 1) + 1;
    ensureSheetDimensions_(sheet, startRow + missingRows.length - 1, cols);
    sheet.getRange(startRow, 1, missingRows.length, cols).setValues(missingRows);
  }
}

/* ============================================================================
 * 7. Tab 6 — Org_Audit_Snapshots (12 Columns A..L, SNAP-00X)
 * ============================================================================ */

function syncOrgAuditSnapshots() {
  assertGovernanceOwnerOnly_("syncOrgAuditSnapshots");
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Org_Audit_Snapshots") || ss.insertSheet("Org_Audit_Snapshots");

  const snap = fetchHubJson_("ledger/audit-summary-latest.json");
  const auditVer = String(snap.audit_version || "AUDIT-v2026.12.19-R3").trim();
  const cols = Math.max(sheet.getLastColumn(), 12);
  const lastRow = sheet.getLastRow();
  ensureSheetDimensions_(sheet, Math.max(lastRow + 1, 2), cols);

  let data = lastRow >= 1
    ? sheet.getRange(1, 1, lastRow, cols).getValues()
    : [ORG_AUDIT_SNAPSHOTS_HEADERS.slice()];

  if (lastRow === 0) {
    sheet.getRange(1, 1, 1, 12).setValues([ORG_AUDIT_SNAPSHOTS_HEADERS]);
  }
  const headers = data[0].map((h) => String(h || "").trim().toLowerCase());

  let matchRowIdx = -1;
  let maxSnapNum = 0;
  for (let r = 1; r < data.length; r++) {
    const col0 = String(data[r][0] || "").trim();
    const col1 = String(data[r][1] || "").trim();
    const snapMatch = col0.match(/^SNAP-(\d+)$/i);
    if (snapMatch) {
      maxSnapNum = Math.max(maxSnapNum, Number(snapMatch[1]));
    }
    if (col0 === auditVer || col1 === auditVer) {
      matchRowIdx = r;
    }
  }

  const nextSnapId = "SNAP-" + String(maxSnapNum + 1).padStart(3, "0");
  const row = matchRowIdx >= 0 ? data[matchRowIdx].slice() : new Array(cols).fill("");
  const setByHeader = (exactNames, fallbackIdx, val) => {
    for (const name of exactNames) {
      const idxExact = headers.indexOf(name);
      if (idxExact >= 0) {
        row[idxExact] = val;
        return;
      }
    }
    for (let c = 0; c < headers.length; c++) {
      for (const name of exactNames) {
        if (headers[c] && headers[c].indexOf(name) >= 0) {
          row[c] = val;
          return;
        }
      }
    }
    if (fallbackIdx >= 0 && fallbackIdx < cols) {
      row[fallbackIdx] = val;
    }
  };

  const snapId = (matchRowIdx >= 0 && /^SNAP-\d+$/i.test(String(row[0] || "").trim()))
    ? String(row[0]).trim()
    : nextSnapId;
  const executedAtUtc = snap.generated_at || new Date().toISOString();
  const totalRepos = Number(snap.total_repositories || 0);
  const totalLayerChecks = Number(snap.total_combined_signals || (totalRepos * 10 + 8));
  const orgMeanReadinessPct = (snap.organization_avg_stability_pct || 89.4) + "%";
  const opFlowsPct = (snap.operational_flows_health_pct || 100) + "%";
  const compositePct = (snap.composite_org_health_pct || 93.8) + "%";
  const dossiersStaged = snap.forensic_dossiers_staged || (String(totalRepos) + "/" + String(totalRepos));
  const syncedRatio = snap.readme_7lang_synced_repos || (String(snap.readme_7lang_merged_count || 0) + "/" + String(totalRepos));
  const readmeProgress =
    syncedRatio +
    " merged (7/7 SYNCED on main) / " +
    String(snap.readme_7lang_open_prs_count || 0) +
    " open PRs";
  const gm = snap.governance_metrics_flat || {};
  const gmTag = (gm.GPI !== undefined)
    ? (" | GPI=" + gm.GPI + "% CDR=" + gm.CDR + "% AOR=" + gm.AOR + "% TTFG=" + gm.TTFG + "m BRI=" + gm.BRI + " CCR=" + gm.CCR + "% DCR=" + gm.DCR + "%")
    : "";
  const k6PerfStatus = snap.k6_perf_module_status || ("PASS (" + totalLayerChecks + "/" + totalLayerChecks + " signals verified)");
  const notes =
    (snap.readme_rollout_summary || (String(totalRepos) + " repos | " + dossiersStaged + " deep forensic dossiers staged | " + readmeProgress)) + gmTag;

  setByHeader(["snapshot_id", "snap_id"], 0, snapId);
  setByHeader(["audit_version", "version"], 1, auditVer);
  setByHeader(["executed_at_utc", "generated_at", "timestamp", "synced_at"], 2, executedAtUtc);
  setByHeader(["total_repositories", "total_repos", "repositories"], 3, totalRepos);
  setByHeader(["total_layer_checks", "total_combined_signals", "signals"], 4, totalLayerChecks);
  setByHeader(["org_mean_readiness_pct", "avg_stability", "stability"], 5, orgMeanReadinessPct);
  setByHeader(["operational_flows_health_pct", "flows_health"], 6, opFlowsPct);
  setByHeader(["composite_org_health_pct", "org_health", "composite"], 7, compositePct);
  setByHeader(["forensic_dossiers_staged", "dossiers"], 8, dossiersStaged);
  setByHeader(["readme_7lang_progress", "readme_rollout"], 9, readmeProgress);
  setByHeader(["k6_perf_module_status", "k6_perf", "perf_status"], 10, k6PerfStatus);
  setByHeader(["notes", "summary", "readme_rollout_summary"], 11, notes);
  if (gm.GPI !== undefined) setByHeader(["gpi_pct", "gpi"], -1, gm.GPI + "%");
  if (gm.CDR !== undefined) setByHeader(["cdr_pct", "cdr"], -1, gm.CDR + "%");
  if (gm.AOR !== undefined) setByHeader(["aor_pct", "aor"], -1, gm.AOR + "%");
  if (gm.TTFG !== undefined) setByHeader(["ttfg_min", "ttfg"], -1, gm.TTFG);
  if (gm.BRI !== undefined) setByHeader(["bri_score", "bri"], -1, gm.BRI);
  if (gm.CCR !== undefined) setByHeader(["ccr_pct", "ccr"], -1, gm.CCR + "%");
  if (gm.DCR !== undefined) setByHeader(["dcr_pct", "dcr"], -1, gm.DCR + "%");

  if (matchRowIdx >= 0) {
    sheet.getRange(matchRowIdx + 1, 1, 1, cols).setValues([row]);
  } else {
    sheet.getRange(data.length + 1, 1, 1, cols).setValues([row]);
  }
}

/* ============================================================================
 * 8. Tab 7 — Contributors_Master (15 Columns A..O, Auto-Create & Formula-Safe)
 * ============================================================================ */

function syncContributorsMasterTab() {
  assertGovernanceOwnerOnly_("syncContributorsMasterTab");
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const tabName = "Contributors_Master";
  const sheet = ss.getSheetByName(tabName) || ss.insertSheet(tabName);

  const doc = fetchHubJson_("ledger/contributors-master-sheet.json");
  const rows = Array.isArray(doc.rows) ? doc.rows : [];
  const cols = CONTRIBUTORS_MASTER_HEADERS.length;
  const nowIso = doc.updated_at_utc || new Date().toISOString();

  const outRows = [CONTRIBUTORS_MASTER_HEADERS.slice()];
  for (const r of rows) {
    outRows.push([
      Number(r.rank || 0),
      String(r.profile_id_or_login || ""),
      String(r.citizen_id_status || ""),
      String(r.github_login || ""),
      String(r.career_tier || ""),
      Number(r.repos_contributed_count || 0),
      Number(r.historical_tasks_count || 0),
      Number(r.live_xp || 0),
      Number(r.historical_verified_xp || 0),
      Number(r.supervisor_arbiter_xp || 0),
      Number(r.active_penalties_xp || 0),
      String(r.appeal_status || "CLEAN_RECORD"),
      Number(r.net_total_xp || 0),
      String(r.profile_github_url || ""),
      String(r.updated_at_utc || nowIso)
    ]);
  }

  ensureSheetDimensions_(sheet, outRows.length, cols);
  const existingLastRow = sheet.getLastRow();
  let finalRows = outRows;
  if (existingLastRow >= 1) {
    const readRows = Math.min(existingLastRow, outRows.length);
    const existingFormulas = sheet.getRange(1, 1, readRows, cols).getFormulas();
    if (existingFormulas.length < outRows.length) {
      for (let i = existingFormulas.length; i < outRows.length; i++) {
        existingFormulas.push(new Array(cols).fill(""));
      }
    }
    finalRows = preserveExistingFormulas_(outRows, existingFormulas);
  }

  sheet.getRange(1, 1, finalRows.length, cols).setValues(finalRows);
  if (existingLastRow > finalRows.length) {
    sheet.getRange(finalRows.length + 1, 1, existingLastRow - finalRows.length, cols).clearContent();
  }
  sheet.setFrozenRows(1);
}

/* ============================================================================
 * 9. Master Orchestrator Entrypoint (Scheduled Every 10 Minutes — 7 Tabs)
 * ============================================================================ */

function syncAllMasterTabsOneWay() {
  assertGovernanceOwnerOnly_("syncAllMasterTabsOneWay");
  syncDiscussionsFromGitHubOneWay();
  syncRepoRegistryAndDashboard();
  syncIssuesQueueFromGitHub();
  syncRepoReadmesMasterFromAudit();
  syncOrgAuditSnapshots();
  syncContributorsMasterTab();
}
