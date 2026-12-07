/**
 * WORLD-OF-METARANG Task Hub — Google Sheets Control Center Bridge (v2.1.0)
 * Paste into Extensions > Apps Script inside your imported Google Sheet.
 * Set Script Properties:
 *   WORKER_BASE_URL = https://world-of-metarang-governance-worker.<subdomain>.workers.dev
 *   WORKER_API_KEY  = <matching Cloudflare Worker secret>
 */

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("🚀 WORLD-OF-METARANG Hub")
    .addItem("۱. انتشار تسک‌های READY در task-hub", "publishReadyTasks")
    .addItem("۲. همگام‌سازی و بایگانی خودکار تمپلیت‌ها (Safe Auto-Merge)", "syncTemplateSchema")
    .addItem("۳. انتقال تسک‌های SCHEDULED رسیده به موعد", "dispatchDueTasks")
    .addToUi();
}

function getConfig_() {
  const props = PropertiesService.getScriptProperties();
  const baseUrl = props.getProperty("WORKER_BASE_URL");
  const apiKey = props.getProperty("WORKER_API_KEY");
  if (!baseUrl || !apiKey) {
    throw new Error("لطفاً WORKER_BASE_URL و WORKER_API_KEY را در Script Properties تنظیم کنید.");
  }
  return { baseUrl: baseUrl.replace(/\/+$/, ""), apiKey };
}

function publishReadyTasks() {
  const { baseUrl, apiKey } = getConfig_();
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName("Issues_Queue");
  const data = sheet.getDataRange().getValues();
  const headers = data[0];
  const col = (name) => headers.indexOf(name);

  let count = 0;
  for (let r = 1; r < data.length; r++) {
    const row = data[r];
    if (row[col("hub_status")] !== "READY_FOR_HUB") continue;
    if (row[col("hub_issue_url")]) continue;

    sheet.getRange(r + 1, col("hub_status") + 1).setValue("PROCESSING");
    SpreadsheetApp.flush();

    const payload = {
      task_uid: row[col("task_uid")],
      epic_uid: row[col("epic_uid")],
      depends_on: row[col("depends_on")],
      target_repo: row[col("target_repo")],
      domain: row[col("domain")],
      tier: row[col("tier")],
      tech_status: row[col("tech_status")],
      base_score: row[col("base_score")],
      skills_tags: row[col("skills_tags")],
      title: row[col("title")],
      body_markdown: row[col("body_markdown")],
      hub_issue_url: row[col("hub_issue_url")],
      template_version: "v2.1.0",
    };

    try {
      const resp = UrlFetchApp.fetch(`${baseUrl}/api/publish-hub-issue`, {
        method: "post",
        contentType: "application/json",
        headers: { "X-API-Key": apiKey },
        payload: JSON.stringify(payload),
        muteHttpExceptions: true,
      });
      const resJson = JSON.parse(resp.getContentText());
      if (resp.getResponseCode() === 200 && resJson.hub_issue_url) {
        sheet.getRange(r + 1, col("hub_status") + 1).setValue("IN_HUB");
        sheet.getRange(r + 1, col("hub_issue_url") + 1).setValue(resJson.hub_issue_url);
        sheet.getRange(r + 1, col("error_log") + 1).setValue("");
        count++;
      } else {
        sheet.getRange(r + 1, col("hub_status") + 1).setValue("ERROR");
        sheet.getRange(r + 1, col("error_log") + 1).setValue(resp.getContentText().slice(0, 300));
      }
    } catch (e) {
      sheet.getRange(r + 1, col("hub_status") + 1).setValue("ERROR");
      sheet.getRange(r + 1, col("error_log") + 1).setValue(String(e));
    }
  }
  SpreadsheetApp.getUi().alert(`تعداد ${count} تسک با موفقیت در WORLD-OF-METARANG/task-hub منتشر شد.`);
}

function syncTemplateSchema() {
  const { baseUrl, apiKey } = getConfig_();
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName("Template_Schema");
  const rows = sheet.getDataRange().getValues();
  const headers = rows[0];
  const idx = (k) => headers.indexOf(k);

  const grouped = {};
  let version = "v2.1.0";
  for (let r = 1; r < rows.length; r++) {
    const row = rows[r];
    if (String(row[idx("active")]).toUpperCase() !== "TRUE") continue;
    const tid = row[idx("template_id")];
    version = row[idx("schema_version")] || version;
    if (!grouped[tid]) {
      grouped[tid] = {
        id: tid,
        name: row[idx("template_name")],
        description: row[idx("template_name")],
        title_prefix: `[${tid.toUpperCase()}] `,
        title_suffix: " | رزومه بین الملل متن باز",
        labels: ["stage:backlog", "track:open-source"],
        fields: [],
      };
    }
    const ftype = row[idx("field_type")];
    const optsRaw = String(row[idx("options")] || "").trim();
    const fieldObj = {
      id: row[idx("field_key")],
      parser_key: row[idx("parser_key")] || row[idx("field_key")],
      field_level: row[idx("field_level")] || "mandatory",
      type: ftype,
      label: row[idx("field_label")],
      placeholder: row[idx("placeholder")] || "",
      required: String(row[idx("required")]).toUpperCase() === "TRUE",
    };
    if (ftype === "dropdown" && optsRaw) {
      fieldObj.options = optsRaw.split("|").map((s) => s.trim());
    } else if (ftype === "checkboxes" && optsRaw) {
      fieldObj.options = optsRaw.split("|").map((s) => ({ label: s.trim(), required: true }));
    }
    grouped[tid].fields.push(fieldObj);
  }

  const payload = { schema_version: version, organization: "WORLD-OF-METARANG", templates: Object.values(grouped) };
  const resp = UrlFetchApp.fetch(`${baseUrl}/api/sync-templates`, {
    method: "post",
    contentType: "application/json",
    headers: { "X-API-Key": apiKey },
    payload: JSON.stringify(payload),
    muteHttpExceptions: true,
  });
  SpreadsheetApp.getUi().alert(`نتیجه همگام‌سازی و بایگانی (Safe Auto-Merge):\n${resp.getContentText()}`);
}

function dispatchDueTasks() {
  const { baseUrl, apiKey } = getConfig_();
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName("Issues_Queue");
  const data = sheet.getDataRange().getValues();
  const headers = data[0];
  const col = (name) => headers.indexOf(name);
  const now = new Date();
  let moved = 0;

  for (let r = 1; r < data.length; r++) {
    const row = data[r];
    if (row[col("hub_status")] !== "IN_HUB") continue;
    if (row[col("dispatch_status")] !== "SCHEDULED") continue;
    const hubUrl = String(row[col("hub_issue_url")] || "");
    const dueRaw = row[col("dispatch_at")];
    if (!hubUrl || !dueRaw || new Date(dueRaw) > now) continue;

    const numMatch = hubUrl.match(/\/issues\/(\d+)$/);
    if (!numMatch) continue;

    const resp = UrlFetchApp.fetch(`${baseUrl}/api/dispatch-task`, {
      method: "post",
      contentType: "application/json",
      headers: { "X-API-Key": apiKey },
      payload: JSON.stringify({
        issue_number: Number(numMatch[1]),
        target_repo: row[col("target_repo")],
      }),
      muteHttpExceptions: true,
    });
    const resJson = JSON.parse(resp.getContentText());
    if (resp.getResponseCode() === 200 && resJson.target_issue_url) {
      sheet.getRange(r + 1, col("dispatch_status") + 1).setValue("DISPATCHED");
      sheet.getRange(r + 1, col("target_issue_url") + 1).setValue(resJson.target_issue_url);
      moved++;
    }
  }
  SpreadsheetApp.getUi().alert(`تعداد ${moved} تسک به مخازن تخصصی WORLD-OF-METARANG منتقل شد.`);
}
