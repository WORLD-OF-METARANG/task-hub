/**
 * Module 06 — Transparent Fan-Out Dispatcher & Bi-Directional Worker Webhook Receiver (`doPost`).
 * Strictly <= 140 LOC (AE-MOD-01) · Zero hardcoded repository lists or counts (AE-HC-02).
 */

function jsonResponse_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function dispatchDueTasks() {
  const cfg = getWorkerBridgeConfig_();
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName("Issues_Queue");
  const data = sheet.getDataRange().getValues();
  const headers = data[0] || [];
  const now = new Date();
  let moved = 0;

  for (let r = 1; r < data.length; r++) {
    const row = data[r];
    if (String(optCol_(row, headers, "hub_status", "")).trim() !== "IN_HUB") continue;
    if (String(optCol_(row, headers, "dispatch_status", "")).trim() !== "SCHEDULED") continue;
    const hubUrl = String(optCol_(row, headers, "hub_issue_url", "")).trim();
    const dueRaw = String(optCol_(row, headers, "dispatch_at", "")).trim();
    if (!hubUrl) continue;
    if (dueRaw && dueRaw !== "PENDING_DEPS" && !isNaN(Date.parse(dueRaw)) && new Date(dueRaw) > now) continue;

    const numMatch = hubUrl.match(/\/issues\/(\d+)$/);
    if (!numMatch) continue;

    const resp = UrlFetchApp.fetch(cfg.baseUrl + "/api/dispatch-task", {
      method: "post",
      contentType: "application/json",
      headers: { "X-API-Key": cfg.apiKey },
      payload: JSON.stringify({
        issue_number: Number(numMatch[1]),
        target_repo: optCol_(row, headers, "target_repo", ""),
        shared_repos: optCol_(row, headers, "shared_repos", ""),
        fanout_mode: optCol_(row, headers, "fanout_mode", "SINGLE_REPO"),
        target_directory: optCol_(row, headers, "target_directory", "")
      }),
      muteHttpExceptions: true
    });
    const resJson = JSON.parse(resp.getContentText());
    if (resp.getResponseCode() === 200 && (resJson.target_issue_url || (resJson.mirrored_issues && resJson.mirrored_issues.length))) {
      setCellIfCol_(sheet, r + 1, headers, "dispatch_status", "DISPATCHED_MIRRORED");
      const urls = (resJson.mirrored_issues && resJson.mirrored_issues.length) ? resJson.mirrored_issues.join(" , ") : resJson.target_issue_url;
      setCellIfCol_(sheet, r + 1, headers, "target_issue_url", urls);
      if (resJson.progress_ratio) setCellIfCol_(sheet, r + 1, headers, "progress_ratio", "'" + resJson.progress_ratio);
      setCellIfCol_(sheet, r + 1, headers, "error_log", (resJson.errors && resJson.errors.length) ? JSON.stringify(resJson.errors).slice(0, 300) : "");
      moved++;
      if (typeof Utilities !== "undefined" && Utilities.sleep) Utilities.sleep(1100);
    } else {
      setCellIfCol_(sheet, r + 1, headers, "error_log", resp.getContentText().slice(0, 300));
    }
  }
  return { ok: true, dispatched: moved };
}

function doPost(e) {
  try {
    const props = PropertiesService.getScriptProperties();
    const expectedKey = String(props.getProperty("WORKER_API_KEY") || "").trim().replace(/^["']+|["']+$/g, "");
    const body = JSON.parse((e && e.postData && e.postData.contents) || "{}");
    if (!expectedKey || String(body.api_key || "") !== expectedKey) {
      return jsonResponse_({ ok: false, error: "Unauthorized" });
    }

    const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName("Issues_Queue");
    const data = sheet.getDataRange().getValues();
    const headers = data[0] || [];
    const uidCol = headers.indexOf("task_uid");
    const hubStCol = headers.indexOf("hub_status");
    const dispStCol = headers.indexOf("dispatch_status");
    const depCol = headers.indexOf("depends_on");

    const targetUid = String(body.task_uid || "").trim().toUpperCase();
    if (!targetUid) return jsonResponse_({ ok: false, error: "Missing task_uid" });

    let matchedRow1 = -1;
    const statusMap = {};
    for (let r = 1; r < data.length; r++) {
      const u = String(data[r][uidCol] || "").trim().toUpperCase();
      if (u) statusMap[u] = String(data[r][hubStCol] || "").trim().toUpperCase();
      if (u === targetUid) matchedRow1 = r + 1;
    }
    if (matchedRow1 < 0) return jsonResponse_({ ok: false, error: "task_uid not found in Issues_Queue", task_uid: targetUid });

    const directFields = ["hub_status", "dispatch_status", "progress_ratio", "hub_issue_url", "target_issue_url"];
    for (let f = 0; f < directFields.length; f++) {
      if (body[directFields[f]]) setCellIfCol_(sheet, matchedRow1, headers, directFields[f], body[directFields[f]]);
    }
    if (body.hub_status) statusMap[targetUid] = String(body.hub_status).toUpperCase();
    const optFields = [["assignee_github", "assignee_github"], ["citizen_id", "citizen_id"], ["sla_due", "sla_due"], ["note", "error_log"]];
    for (let k = 0; k < optFields.length; k++) {
      if (body[optFields[k][0]] !== undefined) setCellIfCol_(sheet, matchedRow1, headers, optFields[k][1], body[optFields[k][0]]);
    }

    const unlocked = [];
    if (String(body.hub_status || "").toUpperCase() === "COMPLETED" && depCol >= 0) {
      for (let r = 1; r < data.length; r++) {
        const rowUid = String(data[r][uidCol] || "").trim().toUpperCase();
        if (!rowUid || rowUid === targetUid) continue;
        const rawDeps = String(data[r][depCol] || "").trim();
        if (!rawDeps || rawDeps.toUpperCase() === "NONE") continue;
        const depList = rawDeps.split(/[,;\s]+/).map(function (s) { return s.trim().toUpperCase(); }).filter(Boolean);
        if (depList.indexOf(targetUid) < 0) continue;
        const allDone = depList.every(function (d) { return statusMap[d] === "COMPLETED" || statusMap[d] === "DONE"; });
        if (!allDone) continue;
        const curDisp = String(data[r][dispStCol] || "").trim().toUpperCase();
        const curHub = String(data[r][hubStCol] || "").trim().toUpperCase();
        if (curDisp === "DRAFT") setCellIfCol_(sheet, r + 1, headers, "hub_status", "DEPS_READY_DRAFT");
        else if (curHub === "IN_HUB" && curDisp === "BLOCKED") {
          setCellIfCol_(sheet, r + 1, headers, "dispatch_status", "SCHEDULED");
          setCellIfCol_(sheet, r + 1, headers, "dispatch_at", new Date().toISOString());
        } else if (curHub === "BLOCKED") setCellIfCol_(sheet, r + 1, headers, "hub_status", "READY_FOR_HUB");
        unlocked.push(rowUid);
      }
    }

    SpreadsheetApp.flush();
    return jsonResponse_({ ok: true, updated: targetUid, unlocked_downstream: unlocked });
  } catch (err) {
    return jsonResponse_({ ok: false, error: String(err) });
  }
}
