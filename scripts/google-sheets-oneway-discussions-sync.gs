/**
 * WORLD-OF-METARANG — 22-Column One-Way Discussions Mirror & 39-Repo Audit Sync
 * - Columns P..U (LinkedIn, Medium/Substack, Instagram, Portal News, YouTube, Metaverse University)
 *   are preserved across every 10-minute sync.
 * - syncRepoReadmesMasterFromAudit() updates Audit-Version & Stability % in Repo_Readmes_Master.
 */
function syncDiscussionsFromGitHubOneWay() {
  const queueRawUrl = "https://raw.githubusercontent.com/WORLD-OF-METARANG/task-hub/main/ledger/discussions-publication-queue.json";
  const targetTabName = "Discussions_Queue";
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName(targetTabName) || ss.insertSheet(targetTabName);

  const resp = UrlFetchApp.fetch(queueRawUrl, { muteHttpExceptions: true, headers: { "Cache-Control": "no-cache" } });
  if (resp.getResponseCode() !== 200) throw new Error("HTTP " + resp.getResponseCode());
  const queueDoc = JSON.parse(resp.getContentText("UTF-8"));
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
    const defSoc = isPub ? "READY_FOR_SOCIAL_SYNDICATION" : "AWAITING_10MIN_GITHUB_PUBLISH";
    const pres = existingSocial[cid] || [defSoc, defSoc, defSoc, defSoc, defSoc, defSoc];
    outRows.push([
      cid,
      it.discussionNumber ? ("#" + it.discussionNumber) : "QUEUED (10-min)",
      it.categorySlug || "",
      it.targetRepo || "",
      "🔒 SHEET_PUBLISH_LOCKED (GitHub-Only)",
      isPub ? "PUBLISHED_ON_GITHUB" : "STAGED_IN_GITHUB_10MIN_QUEUE",
      it.discussionUrl || "",
      it.specialistGithub ? ((it.citizenId || "—") + " (@" + it.specialistGithub + ")") : "WORLD-OF-METARANG Governance",
      it.finalXp ? ("+" + it.finalXp + " XP (ON-TIME)") : ("Base " + (it.baseScore || "—") + " XP"),
      "EN " + (it.proseWordsEn || 615) + "w | FA " + (it.proseWordsFa || 750) + "w (~" + (it.estimatedReadMinutes || 7) + " min)",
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

function syncRepoReadmesMasterFromAudit() {
  const auditUrl = "https://raw.githubusercontent.com/WORLD-OF-METARANG/task-hub/main/ledger/org-39-repo-audit-report.json";
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const sheet = ss.getSheetByName("Repo_Readmes_Master");
  if (!sheet) return;
  const resp = UrlFetchApp.fetch(auditUrl, { muteHttpExceptions: true, headers: { "Cache-Control": "no-cache" } });
  if (resp.getResponseCode() !== 200) return;
  const rep = JSON.parse(resp.getContentText("UTF-8"));
  const bySlug = {};
  for (const r of (rep.repositories || [])) bySlug[r.repo_slug] = r;

  const lastRow = sheet.getLastRow();
  if (lastRow < 2) return;
  const range = sheet.getRange(2, 1, lastRow - 1, 12);
  const vals = range.getValues();
  for (let i = 0; i < vals.length; i++) {
    const slug = String(vals[i][1] || "").trim();
    const hit = bySlug[slug];
    if (hit) {
      vals[i][5] = rep.audit_version;
      vals[i][6] = hit.stability_score_pct + "%";
      vals[i][10] = hit.locales_synced;
      vals[i][11] = hit.microdata_schema ? "VERIFIED (Schema.org Microdata)" : "QUEUED (Schema.org SoftwareSourceCode Microdata)";
    }
  }
  range.setValues(vals);
}
