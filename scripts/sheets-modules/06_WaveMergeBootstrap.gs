/**
 * Module 06B — Unsigned Byte-to-Hex HMAC Helper, Remote Trigger Bootstrap & Simple onEdit Guard.
 * Strictly <= 85 LOC (AE-MOD-01) · Zero hardcoded secrets/IDs · Fault-isolated trigger installer.
 */

function computeWaveHmacHex_(secret, message) {
  const msgBytes = Utilities.newBlob(String(message || ""), "UTF-8").getBytes();
  const keyBytes = Utilities.newBlob(String(secret || ""), "UTF-8").getBytes();
  const rawSig = Utilities.computeHmacSha256Signature(msgBytes, keyBytes);
  const hex = [];
  for (let i = 0; i < rawSig.length; i++) {
    const unsigned = rawSig[i] < 0 ? rawSig[i] + 256 : rawSig[i];
    const part = unsigned.toString(16);
    hex.push(part.length === 1 ? "0" + part : part);
  }
  return hex.join("");
}

function remoteBootstrapWaveMerge(spreadsheetId, hmacSecret, workerUrl) {
  const props = PropertiesService.getScriptProperties();
  const saved = [];
  const sid = String(spreadsheetId || "").trim();
  const sec = String(hmacSecret || "").trim();
  const url = String(workerUrl || "").trim().replace(/\/+$/, "");

  if (sid) {
    props.setProperty("BOUND_SPREADSHEET_ID", sid);
    saved.push("BOUND_SPREADSHEET_ID");
  }
  if (sec) {
    props.setProperty("XP_AWARD_HMAC_SECRET", sec);
    saved.push("XP_AWARD_HMAC_SECRET");
  }
  if (url) {
    props.setProperty("WORKER_MERGE_BASE_URL", url);
    if (!props.getProperty("WORKER_BASE_URL")) props.setProperty("WORKER_BASE_URL", url);
    saved.push("WORKER_MERGE_BASE_URL");
  }

  const targetSid = sid || String(props.getProperty("BOUND_SPREADSHEET_ID") || "").trim();
  let triggerInstalled = false;
  let triggerNote = "SKIPPED_NO_SPREADSHEET_ID";

  if (targetSid) {
    try {
      const existing = ScriptApp.getProjectTriggers() || [];
      for (let i = 0; i < existing.length; i++) {
        if (existing[i].getHandlerFunction() === "handleRemediationWaveEditTrigger") {
          ScriptApp.deleteTrigger(existing[i]);
        }
      }
      const trig = ScriptApp.newTrigger("handleRemediationWaveEditTrigger").forSpreadsheet(targetSid).onEdit().create();
      triggerInstalled = Boolean(trig);
      triggerNote = "INSTALLED_OK";
    } catch (trigErr) {
      triggerInstalled = false;
      triggerNote = "TRIGGER_ISOLATED: " + String(trigErr && trigErr.message ? trigErr.message : trigErr).slice(0, 120);
    }
  }
  return { ok: true, propertiesSavedCount: saved.length, triggerInstalled: triggerInstalled, triggerStatus: triggerNote };
}

function guardSimpleWaveMergeEdit_(e) {
  if (!e || !e.range || typeof e.range.getSheet !== "function") return;
  const sheet = e.range.getSheet();
  if (!sheet || sheet.getName() !== "Remediation_Waves") return;
  const row = e.range.getRow();
  const col = e.range.getColumn();
  if (row < 2 || col !== 16) return;
  const checked = e.value === true || String(e.value || "").toUpperCase() === "TRUE" || e.range.getValue() === true;
  if (!checked) return;
  const readyState = String(sheet.getRange(row, 15).getValue() || "").trim().toUpperCase();
  if (readyState === "READY_TO_MERGE") return;
  e.range.setValue(false);
  sheet.getRange(row, 17).setValue("GUARD_BLOCKED @ " + new Date().toISOString() + " · state=" + (readyState || "EMPTY"));
}

function onEdit(e) {
  guardSimpleWaveMergeEdit_(e);
}
