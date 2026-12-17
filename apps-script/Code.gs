/**
 * WORLD-OF-METARANG Task Hub — Google Sheets Control Center Bridge (v2.3.0)
 * Bi-Directional Sync: Manual/Chat Publish Gate -> GitHub -> Automatic Webhook Callback to Sheets.
 * Set Script Properties:
 *   WORKER_BASE_URL = https://world-of-metarang-governance-worker.<subdomain>.workers.dev
 *   WORKER_API_KEY  = <matching Cloudflare Worker secret>
 */

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("🚀 WORLD-OF-METARANG Hub (v2.3)")
    .addItem("۱. انتشار تسک‌های تاییدشده (APPROVED / READY_FOR_HUB) در task-hub", "publishReadyTasks")
    .addItem("۲. همگام‌سازی و بایگانی خودکار تمپلیت‌ها (Safe Auto-Merge)", "syncTemplateSchema")
    .addItem("۳. توزیع تسک‌های تاییدشده در مخازن مشترک (Transparent Fan-Out)", "dispatchDueTasks")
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

function optCol_(row, headers, name, fallbackValue) {
  const idx = headers.indexOf(name);
  return idx >= 0 && row[idx] !== "" && row[idx] !== undefined ? row[idx] : fallbackValue;
}

function setCellIfCol_(sheet, rowIdx1, headers, colName, val) {
  const idx = headers.indexOf(colName);
  if (idx >= 0 && val !== undefined) {
    sheet.getRange(rowIdx1, idx + 1).setValue(val);
  }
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
    const hubSt = String(optCol_(row, headers, "hub_status", "")).trim();
    const dispSt = String(optCol_(row, headers, "dispatch_status", "")).trim();

    // Strict Draft Guard: never publish DRAFT rows unless explicitly approved
    if (dispSt === "DRAFT") continue;
    if (hubSt !== "READY_FOR_HUB" && dispSt !== "APPROVED_TO_PUBLISH") continue;
    if (optCol_(row, headers, "hub_issue_url", "")) continue;

    const estDays = Number(optCol_(row, headers, "estimated_days", 5)) || 5;
    if (estDays > 10) {
      setCellIfCol_(sheet, r + 1, headers, "hub_status", "NEEDS_SPLIT_MAX_10D");
      setCellIfCol_(sheet, r + 1, headers, "error_log", "سقف مجاز هر تسک اجرایی حداکثر ۱۰ روز است؛ لطفاً به زیرتسک‌های خرد تبدیل شود.");
      continue;
    }

    setCellIfCol_(sheet, r + 1, headers, "hub_status", "PROCESSING");
    SpreadsheetApp.flush();

    const payload = {
      task_uid: row[col("task_uid")],
      epic_uid: optCol_(row, headers, "epic_uid", ""),
      depends_on: optCol_(row, headers, "depends_on", ""),
      target_repo: row[col("target_repo")],
      shared_repos: optCol_(row, headers, "shared_repos", ""),
      fanout_mode: optCol_(row, headers, "fanout_mode", "SINGLE_REPO"),
      target_directory: optCol_(row, headers, "target_directory", ""),
      directory_rationale: optCol_(row, headers, "directory_rationale", ""),
      estimated_days: estDays,
      milestone: optCol_(row, headers, "milestone", ""),
      sla_due: optCol_(row, headers, "sla_due", ""),
      domain: row[col("domain")],
      tier: row[col("tier")],
      tech_status: optCol_(row, headers, "tech_status", "tech:aligned"),
      base_score: row[col("base_score")],
      skills_tags: optCol_(row, headers, "skills_tags", ""),
      title: row[col("title")],
      body_markdown: row[col("body_markdown")],
      hub_issue_url: optCol_(row, headers, "hub_issue_url", ""),
      template_version: "v2.3.0",
    };

    try {
      const resp = UrlFetchApp.fetch(baseUrl + "/api/publish-hub-issue", {
        method: "post",
        contentType: "application/json",
        headers: { "X-API-Key": apiKey },
        payload: JSON.stringify(payload),
        muteHttpExceptions: true,
      });
      const resJson = JSON.parse(resp.getContentText());
      if (resp.getResponseCode() === 200 && resJson.hub_issue_url) {
        setCellIfCol_(sheet, r + 1, headers, "hub_status", "IN_HUB");
        const hasDeps = String(payload.depends_on || "").trim();
        if ((!hasDeps || hasDeps === "NONE") && dispSt !== "HOLD") {
          setCellIfCol_(sheet, r + 1, headers, "dispatch_status", "SCHEDULED");
        }
        setCellIfCol_(sheet, r + 1, headers, "hub_issue_url", resJson.hub_issue_url);
        setCellIfCol_(sheet, r + 1, headers, "error_log", "");
        count++;
        Utilities.sleep(1100);
      } else {
        setCellIfCol_(sheet, r + 1, headers, "hub_status", "ERROR");
        setCellIfCol_(sheet, r + 1, headers, "error_log", resp.getContentText().slice(0, 300));
      }
    } catch (e) {
      setCellIfCol_(sheet, r + 1, headers, "hub_status", "ERROR");
      setCellIfCol_(sheet, r + 1, headers, "error_log", String(e));
    }
  }
  SpreadsheetApp.getUi().alert("تعداد " + count + " تسک با موفقیت در WORLD-OF-METARANG/task-hub منتشر شد.");
}

function syncTemplateSchema() {
  const { baseUrl, apiKey } = getConfig_();
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName("Template_Schema");
  const rows = sheet.getDataRange().getValues();
  const headers = rows[0];
  const idx = (k) => headers.indexOf(k);

  const grouped = {};
  let version = "v2.2.0";
  for (let r = 1; r < rows.length; r++) {
    const row = rows[r];
    if (String(row[idx("active")]).toUpperCase() !== "TRUE") continue;
    const tid = row[idx("template_id")];
    version = row[idx("schema_version")] || version;
    if (!grouped[tid]) {
      const META_MAP = {
        "01-ui-ux-task": { prefix: "[UI-TASK] ", labels: ["domain:ui-ux", "target:ui-ux", "stage:backlog", "track:open-source"] },
        "02-frontend-task": { prefix: "[FE-TASK] ", labels: ["domain:react", "stage:backlog", "track:open-source"] },
        "03-backend-task": { prefix: "[BE-TASK] ", labels: ["domain:golang", "stage:backlog", "track:open-source"] },
        "04-3d-unity-task": { prefix: "[3D-TASK] ", labels: ["domain:unity", "stage:backlog", "track:open-source"] },
        "05-blockchain-ai-security": { prefix: "[CORE-TASK] ", labels: ["domain:blockchain", "stage:backlog", "track:open-source"] },
        "06-cross-repo-epic": { prefix: "[EPIC] ", labels: ["epic:cross-repo", "stage:backlog", "track:open-source"] },
      };
      const m = META_MAP[tid] || { prefix: "[" + tid.toUpperCase() + "] ", labels: ["stage:backlog", "track:open-source"] };
      grouped[tid] = {
        id: tid,
        name: row[idx("template_name")],
        description: row[idx("template_name")],
        title_prefix: m.prefix,
        title_suffix: " | رزومه بین الملل متن باز",
        labels: m.labels,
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
      fieldObj.options = (optsRaw.indexOf("|") >= 0 ? optsRaw.split("|") : optsRaw.split(",")).map((s) => s.trim()).filter(Boolean);
    } else if (ftype === "checkboxes" && optsRaw) {
      fieldObj.options = optsRaw.split("|").map((s) => ({ label: s.trim(), required: true }));
    }
    grouped[tid].fields.push(fieldObj);
  }

  const payload = { schema_version: version, organization: "WORLD-OF-METARANG", protected_parser_keys: ["task_uid", "target_repo", "tier", "mandatory_spec"], templates: Object.values(grouped) };
  const resp = UrlFetchApp.fetch(baseUrl + "/api/sync-templates", {
    method: "post",
    contentType: "application/json",
    headers: { "X-API-Key": apiKey },
    payload: JSON.stringify(payload),
    muteHttpExceptions: true,
  });
  SpreadsheetApp.getUi().alert("نتیجه همگام‌سازی و بایگانی (Safe Auto-Merge):\n" + resp.getContentText());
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
    const hubUrl = String(optCol_(row, headers, "hub_issue_url", ""));
    const dueRaw = optCol_(row, headers, "dispatch_at", "");
    if (!hubUrl) continue;
    if (dueRaw && dueRaw !== "PENDING_DEPS" && !isNaN(Date.parse(dueRaw)) && new Date(dueRaw) > now) continue;

    const numMatch = hubUrl.match(/\/issues\/(\d+)$/);
    if (!numMatch) continue;

    const resp = UrlFetchApp.fetch(baseUrl + "/api/dispatch-task", {
      method: "post",
      contentType: "application/json",
      headers: { "X-API-Key": apiKey },
      payload: JSON.stringify({
        issue_number: Number(numMatch[1]),
        target_repo: row[col("target_repo")],
        shared_repos: optCol_(row, headers, "shared_repos", ""),
        fanout_mode: optCol_(row, headers, "fanout_mode", "SINGLE_REPO"),
        target_directory: optCol_(row, headers, "target_directory", ""),
      }),
      muteHttpExceptions: true,
    });
    const resJson = JSON.parse(resp.getContentText());
    if (resp.getResponseCode() === 200 && (resJson.target_issue_url || (resJson.mirrored_issues && resJson.mirrored_issues.length))) {
      setCellIfCol_(sheet, r + 1, headers, "dispatch_status", "DISPATCHED_MIRRORED");
      const urls = (resJson.mirrored_issues && resJson.mirrored_issues.length) ? resJson.mirrored_issues.join(" , ") : resJson.target_issue_url;
      setCellIfCol_(sheet, r + 1, headers, "target_issue_url", urls);
      if (resJson.progress_ratio) {
        setCellIfCol_(sheet, r + 1, headers, "progress_ratio", "'" + resJson.progress_ratio);
      }
      if (resJson.errors && resJson.errors.length) {
        setCellIfCol_(sheet, r + 1, headers, "error_log", JSON.stringify(resJson.errors).slice(0, 300));
      } else {
        setCellIfCol_(sheet, r + 1, headers, "error_log", "");
      }
      moved++;
      Utilities.sleep(1100);
    } else {
      setCellIfCol_(sheet, r + 1, headers, "error_log", resp.getContentText().slice(0, 300));
    }
  }
  SpreadsheetApp.getUi().alert("تعداد " + moved + " تسک با حفظ ایشوی مادر در task-hub به مخازن هدف/مشترک توزیع و همگام‌سازی شد.");
}

/**
 * Bi-Directional GitHub -> Cloudflare Worker -> Google Sheets Webhook Receiver
 * Automatically updates task lifecycle state (ASSIGNED, IN_REVIEW, CI_FAILED, DELAYED, REASSIGNED, COMPLETED)
 * and unlocks downstream tasks when all depends_on prerequisites reach COMPLETED (while respecting DRAFT lock).
 */
function doPost(e) {
  try {
    const props = PropertiesService.getScriptProperties();
    const expectedKey = props.getProperty("WORKER_API_KEY");
    const body = JSON.parse((e && e.postData && e.postData.contents) || "{}");
    if (!expectedKey || body.api_key !== expectedKey) {
      return ContentService.createTextOutput(JSON.stringify({ ok: false, error: "Unauthorized" }))
        .setMimeType(ContentService.MimeType.JSON);
    }

    const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName("Issues_Queue");
    const data = sheet.getDataRange().getValues();
    const headers = data[0];
    const uidCol = headers.indexOf("task_uid");
    const hubStCol = headers.indexOf("hub_status");
    const dispStCol = headers.indexOf("dispatch_status");
    const depCol = headers.indexOf("depends_on");

    const targetUid = String(body.task_uid || "").trim().toUpperCase();
    if (!targetUid) {
      return ContentService.createTextOutput(JSON.stringify({ ok: false, error: "Missing task_uid" }))
        .setMimeType(ContentService.MimeType.JSON);
    }

    let matchedRow1 = -1;
    const statusMap = {};
    for (let r = 1; r < data.length; r++) {
      const u = String(data[r][uidCol] || "").trim().toUpperCase();
      if (u) statusMap[u] = String(data[r][hubStCol] || "").trim().toUpperCase();
      if (u === targetUid) matchedRow1 = r + 1;
    }

    if (matchedRow1 < 0) {
      return ContentService.createTextOutput(JSON.stringify({ ok: false, error: "task_uid not found in Issues_Queue", task_uid: targetUid }))
        .setMimeType(ContentService.MimeType.JSON);
    }

    if (body.hub_status) {
      setCellIfCol_(sheet, matchedRow1, headers, "hub_status", body.hub_status);
      statusMap[targetUid] = String(body.hub_status).toUpperCase();
    }
    if (body.dispatch_status) setCellIfCol_(sheet, matchedRow1, headers, "dispatch_status", body.dispatch_status);
    if (body.progress_ratio) setCellIfCol_(sheet, matchedRow1, headers, "progress_ratio", body.progress_ratio);
    if (body.assignee_github !== undefined) setCellIfCol_(sheet, matchedRow1, headers, "assignee_github", body.assignee_github);
    if (body.citizen_id !== undefined) setCellIfCol_(sheet, matchedRow1, headers, "citizen_id", body.citizen_id);
    if (body.sla_due !== undefined) setCellIfCol_(sheet, matchedRow1, headers, "sla_due", body.sla_due);
    if (body.hub_issue_url) setCellIfCol_(sheet, matchedRow1, headers, "hub_issue_url", body.hub_issue_url);
    if (body.target_issue_url) setCellIfCol_(sheet, matchedRow1, headers, "target_issue_url", body.target_issue_url);
    if (body.note !== undefined) setCellIfCol_(sheet, matchedRow1, headers, "error_log", body.note);

    // Cascade Dependency Unlock if this task reached COMPLETED
    const unlocked = [];
    if (String(body.hub_status || "").toUpperCase() === "COMPLETED" && depCol >= 0) {
      for (let r = 1; r < data.length; r++) {
        const rowUid = String(data[r][uidCol] || "").trim().toUpperCase();
        if (!rowUid || rowUid === targetUid) continue;
        const rawDeps = String(data[r][depCol] || "").trim();
        if (!rawDeps || rawDeps.toUpperCase() === "NONE") continue;
        const depList = rawDeps.split(/[,;\s]+/).map((s) => s.trim().toUpperCase()).filter(Boolean);
        if (depList.indexOf(targetUid) < 0) continue;

        const allDone = depList.every((d) => statusMap[d] === "COMPLETED" || statusMap[d] === "DONE");
        if (allDone) {
          const curDisp = String(data[r][dispStCol] || "").trim().toUpperCase();
          const curHub = String(data[r][hubStCol] || "").trim().toUpperCase();
          if (curDisp === "DRAFT") {
            setCellIfCol_(sheet, r + 1, headers, "hub_status", "DEPS_READY_DRAFT");
          } else if (curHub === "IN_HUB" && curDisp === "BLOCKED") {
            setCellIfCol_(sheet, r + 1, headers, "dispatch_status", "SCHEDULED");
            setCellIfCol_(sheet, r + 1, headers, "dispatch_at", new Date().toISOString());
          } else if (curHub === "BLOCKED") {
            setCellIfCol_(sheet, r + 1, headers, "hub_status", "READY_FOR_HUB");
          }
          unlocked.push(rowUid);
        }
      }
    }

    SpreadsheetApp.flush();
    return ContentService.createTextOutput(JSON.stringify({ ok: true, updated: targetUid, unlocked_downstream: unlocked }))
      .setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({ ok: false, error: String(err) }))
      .setMimeType(ContentService.MimeType.JSON);
  }
}
