const GITHUB_QUEUE_RAW_URL = "https://raw.githubusercontent.com/WORLD-OF-METARANG/task-hub/main/ledger/discussions-publication-queue.json";
const TARGET_TAB_NAME = "Discussions_Queue";

function syncDiscussionsFromGitHubOneWay() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sheet = ss.getSheetByName(TARGET_TAB_NAME) || ss.insertSheet(TARGET_TAB_NAME);
  const resp = UrlFetchApp.fetch(GITHUB_QUEUE_RAW_URL, { muteHttpExceptions: true });
  if (resp.getResponseCode() !== 200) throw new Error("HTTP " + resp.getResponseCode());
  const queueDoc = JSON.parse(resp.getContentText("UTF-8"));
  const items = (queueDoc.items || []).slice().sort((a, b) => Number(a.sheetRow || 99999) - Number(b.sheetRow || 99999));

  const headers = [
    "canonical_id", "discussion_number", "category_slug", "target_repo",
    "publish_pipeline_mode", "github_publish_status", "discussion_url",
    "specialist_citizen_id", "verified_xp_and_sla", "words_en_fa_read_time",
    "title_en", "title_fa", "full_prose_en", "full_prose_fa",
    "source_pr_or_issue_url", "linkedin_status_url", "medium_substack_url",
    "instagram_status_url", "portal_news_url", "synced_at_utc"
  ];

  const existingSocial = {};
  const lastRow = sheet.getLastRow();
  if (lastRow >= 2) {
    for (const r of sheet.getRange(2, 1, lastRow - 1, 20).getValues()) {
      const cid = String(r[0] || "").trim();
      if (cid) existingSocial[cid] = [r[15], r[16], r[17], r[18]];
    }
  }

  const nowIso = new Date().toISOString();
  const outRows = [headers];
  for (const it of items) {
    const cid = it.canonicalId;
    const isPub = it.status === "PUBLISHED";
    const defSoc = isPub ? "READY_FOR_SOCIAL_SYNDICATION" : "AWAITING_10MIN_GITHUB_PUBLISH";
    const pres = existingSocial[cid] || [defSoc, defSoc, defSoc, defSoc];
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
      nowIso
    ]);
  }
  sheet.getRange(1, 1, outRows.length, 20).setValues(outRows);
}

function installTenMinuteOneWayMirrorTrigger() {
  for (const tr of ScriptApp.getProjectTriggers()) {
    const fn = tr.getHandlerFunction();
    if (fn === "syncDiscussionsFromGitHubOneWay" || fn.toLowerCase().includes("publishdiscussion")) {
      ScriptApp.deleteTrigger(tr);
    }
  }
  ScriptApp.newTrigger("syncDiscussionsFromGitHubOneWay").timeBased().everyMinutes(10).create();
}
