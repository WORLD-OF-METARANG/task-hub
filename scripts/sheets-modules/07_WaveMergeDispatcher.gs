/**
 * Module 07 — Remediation_Waves Checkbox Merge Dispatcher (`handleRemediationWaveEditTrigger`).
 * Strictly <= 95 LOC (AE-MOD-01) · Lock-guarded · Safe JSON.parse · Zero --admin.
 */

function extractPrNumberFromUrl_(prUrl) {
  const m = String(prUrl || "").trim().match(/\/pull\/(\d+)/i);
  return m ? Number(m[1]) : 0;
}

function collectUpstreamWavePeers_(sheet, currentRow, waveId, mergeSeq) {
  const step = Number(String(mergeSeq || "1/1").split("/")[0]) || 1;
  if (step <= 1) return [];
  const lastRow = Math.max(sheet.getLastRow(), currentRow), peers = [];
  for (let r = 2; r <= lastRow; r++) {
    if (r === currentRow) continue;
    const wId = String(sheet.getRange(r, 1).getValue() || "").trim();
    const seq = String(sheet.getRange(r, 2).getValue() || "").trim();
    if (wId === waveId && (Number(seq.split("/")[0]) || 99) < step) {
      const pUrl = String(sheet.getRange(r, 13).getValue() || "").trim();
      peers.push({
        target_repo: String(sheet.getRange(r, 5).getValue() || "").trim(), merge_seq: seq,
        pr_url: pUrl, pr_number: extractPrNumberFromUrl_(pUrl),
        merge_commit_sha: String(sheet.getRange(r, 14).getValue() || "").trim()
      });
    }
  }
  return peers;
}

function handleRemediationWaveEditTrigger(e) {
  if (!e || !e.range || typeof e.range.getSheet !== "function") return { ok: false, skipped: true };
  const sheet = e.range.getSheet();
  if (!sheet || sheet.getName() !== "Remediation_Waves") return { ok: false, skipped: true };
  const row = e.range.getRow(), col = e.range.getColumn();
  if (row < 2 || col !== 16) return { ok: false, skipped: true };
  if (!(e.range.getValue() === true || String(e.value || "").toUpperCase() === "TRUE")) return { ok: false, skipped: true };

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) {
    e.range.setValue(false);
    sheet.getRange(row, 17).setValue("ERROR @ " + new Date().toISOString() + " · LOCK_BUSY");
    return { ok: false, error: "LOCK_BUSY" };
  }
  try {
    const waveId = String(sheet.getRange(row, 1).getValue() || "").trim();
    const mergeSeq = String(sheet.getRange(row, 2).getValue() || "").trim();
    const targetRepo = String(sheet.getRange(row, 5).getValue() || "").trim();
    const taskUids = String(sheet.getRange(row, 7).getValue() || "").trim();
    const prUrl = String(sheet.getRange(row, 13).getValue() || "").trim();
    const expectedSha = String(sheet.getRange(row, 14).getValue() || "").trim();
    const readyState = String(sheet.getRange(row, 15).getValue() || "").trim().toUpperCase();
    const prNum = extractPrNumberFromUrl_(prUrl);
    if (readyState !== "READY_TO_MERGE" || !prNum || !/^[0-9a-f]{40}$/i.test(expectedSha)) {
      e.range.setValue(false);
      sheet.getRange(row, 17).setValue("ERROR @ " + new Date().toISOString() + " · NOT_READY_OR_INVALID_PR_SHA");
      return { ok: false, error: "NOT_READY_OR_INVALID_PR_SHA" };
    }
    const props = PropertiesService.getScriptProperties();
    const secret = String(props.getProperty("XP_AWARD_HMAC_SECRET") || "").trim();
    const workerUrl = String(props.getProperty("WORKER_MERGE_BASE_URL") || props.getProperty("WORKER_BASE_URL") || "").trim().replace(/\/+$/, "");
    if (!secret || !workerUrl) throw new Error("MISSING_WORKER_HMAC_PROPERTIES");

    const rawBody = JSON.stringify({
      wave_id: waveId, merge_seq: mergeSeq, target_repo: targetRepo, pr_url: prUrl, pr_number: prNum,
      expected_head_sha: expectedSha, operator_citizen_id: "HM-2000001", registered_task_uids: taskUids,
      upstream_peers: collectUpstreamWavePeers_(sheet, row, waveId, mergeSeq)
    });
    const ts = String(Math.floor(Date.now() / 1000)), sig = computeWaveHmacHex_(secret, ts + "." + rawBody);
    const resp = UrlFetchApp.fetch(workerUrl + "/api/sheets-merge-dispatch", {
      method: "post", contentType: "application/json", muteHttpExceptions: true, payload: rawBody,
      headers: { "X-MetaRang-Timestamp": ts, "X-MetaRang-Signature-256": "sha256=" + sig }
    });
    let parsed = {};
    try { parsed = JSON.parse(resp.getContentText("UTF-8") || "{}"); } catch (_) { parsed = { error: String(resp.getContentText() || "").slice(0, 140) }; }
    const utc = String(parsed.merged_at_utc || new Date().toISOString());
    e.range.setValue(false);
    if (resp.getResponseCode() === 200 && parsed.ok) {
      const sha8 = String(parsed.merge_commit_sha || expectedSha).slice(0, 8), st = parsed.merged_base_branch === "staging" ? "STAGED_ON_STAGING" : "MERGED";
      sheet.getRange(row, 8).setValue(st); sheet.getRange(row, 15).setValue(st);
      sheet.getRange(row, 17).setValue(st + " @ " + utc + " · squash_sha=" + sha8 + " · quorum=" + (parsed.quorum || "5/5"));
      sheet.getRange(row, 18).setValue(utc);
      return { ok: true, merge_commit_sha: parsed.merge_commit_sha, merged_state: st };
    }
    sheet.getRange(row, 17).setValue("ERROR @ " + utc + " · HTTP_" + resp.getResponseCode() + ": " + String(parsed.error || "VETO").slice(0, 140));
    return { ok: false, status: resp.getResponseCode(), error: parsed.error || "VETO" };
  } catch (err) {
    e.range.setValue(false);
    sheet.getRange(row, 17).setValue("ERROR @ " + new Date().toISOString() + " · " + String(err && err.message ? err.message : err).slice(0, 150));
    return { ok: false, error: String(err && err.message ? err.message : err) };
  } finally {
    lock.releaseLock();
  }
}
