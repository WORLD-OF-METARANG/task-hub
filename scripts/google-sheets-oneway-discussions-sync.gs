/**
 * WORLD-OF-METARANG — 22-Column One-Way Discussions Mirror & 40-Repo Master Sheet Sync (`MR-GOV-OPS-HARDEN-01`)
 * - Strictly preserves all existing tab names and column headers across:
 *     1) Discussions_Queue (22 columns A..V, SHEET_PUBLISH_LOCKED, preserves P..U social URLs)
 *     2) Repo_Registry (40 active repositories including REPO-040 audit-engine)
 *     3) Dashboard_Summary (40-repo parity + live task-hub completion & XP totals)
 *     4) Issues_Queue (issues #74..latest with live COMPLETED statuses, hosseinqadiri, HM-2000001)
 *     5) Repo_Readmes_Master (40 repos, marks merged 7-lang repos like shared-sdk as 7/7 SYNCED under AUDIT-v2026.12.19-R3)
 *     6) Org_Audit_Snapshots (appends/updates AUDIT-v2026.12.19-R3 snapshot: 40 repos, 23/40 dossiers, 1/40 merged + 22 open PRs)
 */

const RAW_BASE_URL = "https://raw.githubusercontent.com/WORLD-OF-METARANG/task-hub/main";

function fetchHubJson_(relPath) {
  const url = RAW_BASE_URL + "/" + relPath.replace(/^\/+/, "");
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

function syncDiscussionsFromGitHubOneWay() {
  const targetTabName = "Discussions_Queue";
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName(targetTabName) || ss.insertSheet(targetTabName);

  const queueDoc = fetchHubJson_("ledger/discussions-publication-queue.json");
  const items = (queueDoc.items || []).slice().sort((a, b) => Number(a.sheetRow || 99999) - Number(b.sheetRow || 99999));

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

  if (sheet.getMaxColumns() < 22) sheet.insertColumnsAfter(sheet.getMaxColumns(), 22 - sheet.getMaxColumns());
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
      ? ((it.citizenId || "HM-2000001") + " (@" + it.specialistGithub + ")")
      : "WORLD-OF-METARANG Governance";
    const xpCell = it.finalXp
      ? ("+" + it.finalXp + " XP (ON-TIME)")
      : ("Base " + (it.baseScore || "—") + " XP");
    const statusCell = isPub
      ? (isCompleted ? "PUBLISHED_ON_GITHUB (COMPLETED)" : "PUBLISHED_ON_GITHUB")
      : "STAGED_IN_GITHUB_10MIN_QUEUE";

    outRows.push([
      cid,
      it.discussionNumber ? ("#" + it.discussionNumber) : "QUEUED (10-min)",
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
  if (sheet.getMaxRows() < outRows.length) sheet.insertRowsAfter(sheet.getMaxRows(), outRows.length - sheet.getMaxRows());
  sheet.getRange(1, 1, outRows.length, 22).setValues(outRows);
}

function syncRepoRegistryAndDashboard() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const regDoc = fetchHubJson_("schema/repo-registry.json");
  const compDoc = fetchHubJson_("ledger/verified-completions.json");
  const tasksDoc = fetchHubJson_("ledger/tasks-index.json");
  const auditDoc = fetchHubJson_("ledger/audit-summary-latest.json");

  const repos = regDoc.repositories || [];
  const completions = compDoc.completions || [];
  const tasks = tasksDoc.tasks || [];
  const totalXp = Math.round(completions.reduce((acc, c) => acc + Number(c.final_score || 0), 0) * 10) / 10;

  // 1. Repo_Registry (40 active repos including REPO-040 audit-engine, preserving existing headers)
  const regSheet = ss.getSheetByName("Repo_Registry");
  if (regSheet && regSheet.getLastRow() >= 1 && regSheet.getLastColumn() >= 1) {
    const regCols = regSheet.getLastColumn();
    const regData = regSheet.getRange(1, 1, regSheet.getLastRow(), regCols).getValues();
    const headers = regData[0].map((h) => String(h || "").trim());
    const colIdx = (names) => {
      for (const n of names) {
        const i = headers.indexOf(n);
        if (i >= 0) return i;
      }
      return -1;
    };
    const slugCol = colIdx(["repo_slug", "name", "repository", "repo"]);
    const idCol = colIdx(["repo_id", "id"]);
    const urlCol = colIdx(["url", "repo_url", "github_url"]);
    const branchCol = colIdx(["science_branch", "domain", "branch"]);
    const layerCol = colIdx(["layer", "architecture_layer"]);
    const ciCol = colIdx(["ci_profile", "stack", "primary_stack"]);
    const statusCol = colIdx(["migration_status", "status"]);

    if (slugCol >= 0) {
      const existingRowBySlug = {};
      for (let r = 1; r < regData.length; r++) {
        const s = String(regData[r][slugCol] || "").replace(/^WORLD-OF-METARANG\//i, "").trim().toLowerCase();
        if (s) existingRowBySlug[s] = r;
      }
      const newRows = [];
      for (let i = 0; i < repos.length; i++) {
        const rp = repos[i];
        const slug = String(rp.name || rp.repo_slug || "").trim();
        if (!slug) continue;
        const repoId = rp.repo_id || ("REPO-" + String(i + 1).padStart(3, "0"));
        const existingIdx = existingRowBySlug[slug.toLowerCase()];
        const row = existingIdx >= 0 ? regData[existingIdx].slice() : new Array(regCols).fill("");
        if (idCol >= 0 && !row[idCol]) row[idCol] = repoId;
        row[slugCol] = slug;
        if (urlCol >= 0) row[urlCol] = rp.url || ("https://github.com/WORLD-OF-METARANG/" + slug);
        if (branchCol >= 0) row[branchCol] = rp.science_branch || "";
        if (layerCol >= 0) row[layerCol] = rp.layer || "";
        if (ciCol >= 0) row[ciCol] = rp.ci_profile || rp.raw_tech_summary || "";
        if (statusCol >= 0) row[statusCol] = rp.migration_status || "active";
        if (existingIdx >= 0) regData[existingIdx] = row;
        else newRows.push(row);
      }
      if (regData.length > 1) {
        regSheet.getRange(1, 1, regData.length, regCols).setValues(regData);
      }
      if (newRows.length > 0) {
        regSheet.getRange(regData.length + 1, 1, newRows.length, regCols).setValues(newRows);
      }
    }
  }

  // 2. Dashboard_Summary (preserve layout; update metric values matched by label)
  const dashSheet = ss.getSheetByName("Dashboard_Summary");
  if (dashSheet && dashSheet.getLastRow() >= 2 && dashSheet.getLastColumn() >= 2) {
    const dRange = dashSheet.getRange(1, 1, dashSheet.getLastRow(), Math.max(dashSheet.getLastColumn(), 2));
    const dVals = dRange.getValues();
    const nowIso = new Date().toISOString();
    for (let r = 0; r < dVals.length; r++) {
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
    dRange.setValues(dVals);
  }
}

function syncIssuesQueueFromGitHub() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Issues_Queue");
  if (!sheet || sheet.getLastRow() < 1 || sheet.getLastColumn() < 1) return;

  const tasksDoc = fetchHubJson_("ledger/tasks-index.json");
  const compDoc = fetchHubJson_("ledger/verified-completions.json");
  const completionsByUid = {};
  for (const c of (compDoc.completions || [])) {
    const u = String(c.task_uid || "").trim().toUpperCase();
    if (!u) continue;
    if (!completionsByUid[u]) completionsByUid[u] = [];
    completionsByUid[u].push(c);
  }

  const cols = sheet.getLastColumn();
  const data = sheet.getRange(1, 1, sheet.getLastRow(), cols).getValues();
  const headers = data[0].map((h) => String(h || "").trim());
  const idx = (name) => headers.indexOf(name);
  const uidCol = idx("task_uid");
  if (uidCol < 0) return;

  const rowByUid = {};
  for (let r = 1; r < data.length; r++) {
    const u = String(data[r][uidCol] || "").trim().toUpperCase();
    if (u) rowByUid[u] = r;
  }

  const setIf = (row, colName, val) => {
    const c = idx(colName);
    if (c >= 0 && val !== undefined && val !== "") row[c] = val;
  };

  const appended = [];
  for (const t of (tasksDoc.tasks || [])) {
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
    const existingRowIdx = rowByUid[uid];

    if (existingRowIdx >= 0) {
      const dispCol = idx("dispatch_status");
      if (dispCol >= 0 && String(data[existingRowIdx][dispCol] || "").trim().toUpperCase() === "DRAFT") {
        continue;
      }
      const row = data[existingRowIdx];
      if (isCompleted) {
        setIf(row, "hub_status", "COMPLETED");
        setIf(row, "dispatch_status", "COMPLETED");
      } else {
        setIf(row, "hub_status", t.hub_status || "IN_HUB");
      }
      setIf(row, "assignee_github", assignee);
      setIf(row, "citizen_id", citizenId);
      setIf(row, "hub_issue_url", t.issue_url || "");
      setIf(row, "target_repo", t.target_repo || "");
      setIf(row, "base_score", t.base_score || "");
      setIf(row, "tier", t.tier || "");
    } else {
      const row = new Array(cols).fill("");
      setIf(row, "task_uid", uid);
      setIf(row, "epic_uid", t.epic_uid || "");
      setIf(row, "target_repo", t.target_repo || "task-hub");
      setIf(row, "tier", t.tier || "L4-architect");
      setIf(row, "base_score", t.base_score || 1000);
      setIf(row, "hub_status", isCompleted ? "COMPLETED" : "IN_HUB");
      setIf(row, "dispatch_status", isCompleted ? "COMPLETED" : "DISPATCHED_MIRRORED");
      setIf(row, "assignee_github", assignee);
      setIf(row, "citizen_id", citizenId);
      setIf(row, "hub_issue_url", t.issue_url || "");
      setIf(row, "title", t.title || ("[" + uid + "]"));
      appended.push(row);
    }
  }

  if (data.length > 1) {
    sheet.getRange(1, 1, data.length, cols).setValues(data);
  }
  if (appended.length > 0) {
    sheet.getRange(data.length + 1, 1, appended.length, cols).setValues(appended);
  }
}

function syncRepoReadmesMasterFromAudit() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Repo_Readmes_Master");
  if (!sheet) return;
  const rep = fetchHubJson_("ledger/org-40-repo-audit-report.json");
  const repos = rep.repositories || [];
  const bySlug = {};
  for (const r of repos) bySlug[String(r.repo_slug || r.name || "").trim().toLowerCase()] = r;

  const lastRow = sheet.getLastRow();
  const cols = Math.max(sheet.getLastColumn(), 12);
  if (lastRow < 1) return;
  const vals = lastRow >= 2 ? sheet.getRange(2, 1, lastRow - 1, cols).getValues() : [];
  const seen = {};

  for (let i = 0; i < vals.length; i++) {
    const slug = String(vals[i][1] || "").trim().toLowerCase();
    if (!slug) continue;
    seen[slug] = true;
    const hit = bySlug[slug];
    if (hit) {
      vals[i][5] = rep.audit_version;
      vals[i][6] = hit.stability_score_pct + "%";
      vals[i][10] = hit.locales_synced;
      vals[i][11] = hit.microdata_schema
        ? "VERIFIED (Schema.org Microdata)"
        : "QUEUED (Schema.org SoftwareSourceCode Microdata)";
    }
  }

  if (vals.length > 0) {
    sheet.getRange(2, 1, vals.length, cols).setValues(vals);
  }

  // Append any missing repositories (such as REPO-040 audit-engine) so all 40 repos appear
  const missingRows = [];
  for (const hit of repos) {
    const slug = String(hit.repo_slug || hit.name || "").trim();
    if (!slug || seen[slug.toLowerCase()]) continue;
    const row = new Array(cols).fill("");
    row[0] = hit.repo_id || "";
    row[1] = slug;
    row[2] = hit.science_branch || "";
    row[3] = hit.url || ("https://github.com/WORLD-OF-METARANG/" + slug);
    row[4] = hit.ci_profile || "";
    row[5] = rep.audit_version;
    row[6] = hit.stability_score_pct + "%";
    row[7] = hit.forensic_stage || "";
    row[8] = hit.dossier_status || "";
    row[9] = hit.readme_pr_status || "";
    row[10] = hit.locales_synced || "1/7 EN";
    row[11] = hit.microdata_schema
      ? "VERIFIED (Schema.org Microdata)"
      : "QUEUED (Schema.org SoftwareSourceCode Microdata)";
    missingRows.push(row);
  }
  if (missingRows.length > 0) {
    sheet.getRange(lastRow + 1, 1, missingRows.length, cols).setValues(missingRows);
  }
}

function syncOrgAuditSnapshots() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Org_Audit_Snapshots");
  if (!sheet || sheet.getLastRow() < 1 || sheet.getLastColumn() < 1) return;

  const snap = fetchHubJson_("ledger/audit-summary-latest.json");
  const auditVer = String(snap.audit_version || "AUDIT-v2026.12.19-R3").trim();
  const cols = sheet.getLastColumn();
  const data = sheet.getRange(1, 1, sheet.getLastRow(), cols).getValues();
  const headers = data[0].map((h) => String(h || "").trim().toLowerCase());

  let matchRowIdx = -1;
  for (let r = 1; r < data.length; r++) {
    if (String(data[r][0] || "").trim() === auditVer || String(data[r][1] || "").trim() === auditVer) {
      matchRowIdx = r;
      break;
    }
  }

  const row = matchRowIdx >= 0 ? data[matchRowIdx].slice() : new Array(cols).fill("");
  const setByMatch = (patterns, val) => {
    for (let c = 0; c < headers.length; c++) {
      for (const p of patterns) {
        if (headers[c].indexOf(p) >= 0) {
          row[c] = val;
          return;
        }
      }
    }
  };

  setByMatch(["audit_version", "version"], auditVer);
  setByMatch(["generated_at", "timestamp", "date", "synced_at"], snap.generated_at || new Date().toISOString());
  setByMatch(["total_repos", "repositories"], snap.total_repositories || 40);
  setByMatch(["stability", "avg_stability"], (snap.organization_avg_stability_pct || 89.4) + "%");
  setByMatch(["operational", "flows_health"], (snap.operational_flows_health_pct || 100) + "%");
  setByMatch(["composite", "org_health"], (snap.composite_org_health_pct || 93.8) + "%");
  setByMatch(["forensic", "dossiers"], snap.forensic_dossiers_staged || "23/40");
  setByMatch(["readme", "merged", "open_prs", "notes", "summary"],
    snap.readme_rollout_summary || "40 repos | 23/40 deep forensic dossiers staged | 1/40 merged (shared-sdk 7/7 SYNCED) + 22 open PRs"
  );

  if (!row[0]) row[0] = auditVer;
  if (matchRowIdx >= 0) {
    sheet.getRange(matchRowIdx + 1, 1, 1, cols).setValues([row]);
  } else {
    sheet.getRange(data.length + 1, 1, 1, cols).setValues([row]);
  }
}

function syncAllMasterTabsOneWay() {
  syncDiscussionsFromGitHubOneWay();
  syncRepoRegistryAndDashboard();
  syncIssuesQueueFromGitHub();
  syncRepoReadmesMasterFromAudit();
  syncOrgAuditSnapshots();
}
