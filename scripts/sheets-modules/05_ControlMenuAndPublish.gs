/**
 * Module 05 — Google Sheets Control Menu (v2.4.0), Hub Task Publisher & Template Schema Sync.
 * Strictly <= 140 LOC (AE-MOD-01) · Zero hardcoded repository lists or counts (AE-HC-02).
 */

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("🚀 WORLD-OF-METARANG Hub (v2.4)")
    .addItem("۱. همگام‌سازی کامل ۱۰ تب شیت مرکزی (Declarative Sync)", "syncAllMasterTabsDeclarative")
    .addItem("۲. قفل دوگانه مالک + Service Account روی تمام تب‌ها", "authorizeServiceAccountAndLockAllTabs")
    .addItem("۳. نصب تریگر ۱۰ دقیقه‌ای همگام‌سازی خودکار", "installTenMinuteMasterSheetTrigger")
    .addSeparator()
    .addItem("۴. انتشار تسک‌های تاییدشده (APPROVED / READY_FOR_HUB) در task-hub", "publishReadyTasks")
    .addItem("۵. همگام‌سازی و بایگانی خودکار تمپلیت‌ها (Safe Auto-Merge)", "syncTemplateSchema")
    .addItem("۶. توزیع تسک‌های تاییدشده در مخازن مشترک (Transparent Fan-Out)", "dispatchDueTasks")
    .addToUi();
}

function getWorkerBridgeConfig_() {
  const props = PropertiesService.getScriptProperties();
  const baseUrl = String(props.getProperty("WORKER_BASE_URL") || "").trim().replace(/^["']+|["']+$/g, "").replace(/\/+$/, "");
  const apiKey = String(props.getProperty("WORKER_API_KEY") || "").trim().replace(/^["']+|["']+$/g, "");
  if (!baseUrl || !apiKey) throw new Error("WORKER_BASE_URL and WORKER_API_KEY must be configured in ScriptProperties.");
  return { baseUrl: baseUrl, apiKey: apiKey };
}

function optCol_(row, headers, name, fallbackValue) {
  const idx = headers.indexOf(name);
  return idx >= 0 && row[idx] !== "" && row[idx] !== undefined ? row[idx] : fallbackValue;
}

function setCellIfCol_(sheet, rowIdx1, headers, colName, val) {
  const idx = headers.indexOf(colName);
  if (idx >= 0 && val !== undefined) sheet.getRange(rowIdx1, idx + 1).setValue(val);
}

function publishReadyTasks() {
  const cfg = getWorkerBridgeConfig_();
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName("Issues_Queue");
  const data = sheet.getDataRange().getValues(), headers = data[0] || [];
  let count = 0;
  for (let r = 1; r < data.length; r++) {
    const row = data[r];
    const hubSt = String(optCol_(row, headers, "hub_status", "")).trim();
    const dispSt = String(optCol_(row, headers, "dispatch_status", "")).trim();
    if (dispSt === "DRAFT" || (hubSt !== "READY_FOR_HUB" && dispSt !== "APPROVED_TO_PUBLISH") || optCol_(row, headers, "hub_issue_url", "")) continue;
    const estDays = Number(optCol_(row, headers, "estimated_days", 5)) || 5;
    if (estDays > 10) {
      setCellIfCol_(sheet, r + 1, headers, "hub_status", "NEEDS_SPLIT_MAX_10D");
      setCellIfCol_(sheet, r + 1, headers, "error_log", "Max estimated duration per task is 10 days; split into subtasks.");
      continue;
    }
    setCellIfCol_(sheet, r + 1, headers, "hub_status", "PROCESSING");
    SpreadsheetApp.flush();
    const payload = {
      task_uid: optCol_(row, headers, "task_uid", ""), epic_uid: optCol_(row, headers, "epic_uid", ""),
      depends_on: optCol_(row, headers, "depends_on", ""), target_repo: optCol_(row, headers, "target_repo", ""),
      shared_repos: optCol_(row, headers, "shared_repos", ""), fanout_mode: optCol_(row, headers, "fanout_mode", "SINGLE_REPO"),
      target_directory: optCol_(row, headers, "target_directory", ""), directory_rationale: optCol_(row, headers, "directory_rationale", ""),
      estimated_days: estDays, milestone: optCol_(row, headers, "milestone", ""), sla_due: optCol_(row, headers, "sla_due", ""),
      domain: optCol_(row, headers, "domain", ""), tier: optCol_(row, headers, "tier", ""),
      tech_status: optCol_(row, headers, "tech_status", "tech:aligned"), base_score: optCol_(row, headers, "base_score", 0),
      skills_tags: optCol_(row, headers, "skills_tags", ""), title: optCol_(row, headers, "title", ""),
      body_markdown: optCol_(row, headers, "body_markdown", ""), hub_issue_url: "", template_version: "v2.4.0"
    };
    try {
      const resp = UrlFetchApp.fetch(cfg.baseUrl + "/api/publish-hub-issue", {
        method: "post", contentType: "application/json", headers: { "X-API-Key": cfg.apiKey },
        payload: JSON.stringify(payload), muteHttpExceptions: true
      });
      const resJson = JSON.parse(resp.getContentText());
      if (resp.getResponseCode() === 200 && resJson.hub_issue_url) {
        setCellIfCol_(sheet, r + 1, headers, "hub_status", "IN_HUB");
        const hasDeps = String(payload.depends_on || "").trim();
        if ((!hasDeps || hasDeps === "NONE") && dispSt !== "HOLD") setCellIfCol_(sheet, r + 1, headers, "dispatch_status", "SCHEDULED");
        setCellIfCol_(sheet, r + 1, headers, "hub_issue_url", resJson.hub_issue_url);
        setCellIfCol_(sheet, r + 1, headers, "error_log", "");
        count++;
        if (typeof Utilities !== "undefined" && Utilities.sleep) Utilities.sleep(1100);
      } else {
        setCellIfCol_(sheet, r + 1, headers, "hub_status", "ERROR");
        setCellIfCol_(sheet, r + 1, headers, "error_log", resp.getContentText().slice(0, 300));
      }
    } catch (e) {
      setCellIfCol_(sheet, r + 1, headers, "hub_status", "ERROR");
      setCellIfCol_(sheet, r + 1, headers, "error_log", String(e));
    }
  }
  return { ok: true, published: count };
}

function syncTemplateSchema() {
  const cfg = getWorkerBridgeConfig_();
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName("Template_Schema");
  const rows = sheet.getDataRange().getValues(), headers = rows[0] || [], grouped = {};
  let version = "v2.4.0";
  for (let r = 1; r < rows.length; r++) {
    const row = rows[r];
    if (String(optCol_(row, headers, "active", "")).toUpperCase() !== "TRUE") continue;
    const tid = String(optCol_(row, headers, "template_id", "")).trim();
    if (!tid) continue;
    version = String(optCol_(row, headers, "schema_version", version) || version);
    if (!grouped[tid]) {
      grouped[tid] = {
        id: tid, name: optCol_(row, headers, "template_name", tid), description: optCol_(row, headers, "template_name", tid),
        title_prefix: "[" + tid.toUpperCase() + "] ", title_suffix: " | رزومه بین الملل متن باز",
        labels: ["stage:backlog", "track:open-source"], fields: []
      };
    }
    const ftype = String(optCol_(row, headers, "field_type", "input")), optsRaw = String(optCol_(row, headers, "options", "")).trim();
    const fieldObj = {
      id: optCol_(row, headers, "field_key", ""), parser_key: optCol_(row, headers, "parser_key", optCol_(row, headers, "field_key", "")),
      field_level: optCol_(row, headers, "field_level", "mandatory"), type: ftype,
      label: optCol_(row, headers, "field_label", ""), placeholder: optCol_(row, headers, "placeholder", ""),
      required: String(optCol_(row, headers, "required", "")).toUpperCase() === "TRUE"
    };
    if (ftype === "dropdown" && optsRaw) fieldObj.options = (optsRaw.indexOf("|") >= 0 ? optsRaw.split("|") : optsRaw.split(",")).map(function (s) { return s.trim(); }).filter(Boolean);
    else if (ftype === "checkboxes" && optsRaw) fieldObj.options = optsRaw.split("|").map(function (s) { return { label: s.trim(), required: true }; });
    grouped[tid].fields.push(fieldObj);
  }
  const body = { schema_version: version, organization: "WORLD-OF-METARANG", protected_parser_keys: ["task_uid", "target_repo", "tier", "mandatory_spec"], templates: Object.keys(grouped).map(function (k) { return grouped[k]; }) };
  const resp = UrlFetchApp.fetch(cfg.baseUrl + "/api/sync-templates", {
    method: "post", contentType: "application/json", headers: { "X-API-Key": cfg.apiKey }, payload: JSON.stringify(body), muteHttpExceptions: true
  });
  return { ok: resp.getResponseCode() === 200, statusCode: resp.getResponseCode(), body: resp.getContentText() };
}
