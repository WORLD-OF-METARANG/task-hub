/**
 * Module 04 — Orchestrator, Per-Tab Isolation, Trigger Installer & /api/sheets-health Reporter.
 * Strictly <= 140 LOC (AE-MOD-01) · Single-responsibility blast-radius isolation (AE-ISO-03).
 */

function reportSheetsHealthFailure_(contract, report) {
  const sec = (contract && contract.security_policy) || {};
  const props = PropertiesService.getScriptProperties();
  const url = String(props.getProperty(sec.health_webhook_property_key || "BALE_SHEETS_HEALTH_URL") || "").trim();
  const token = String(props.getProperty(sec.health_token_property_key || "BALE_SHEETS_HEALTH_TOKEN") || "").trim();
  if (!url || !token) return { sent: false, reason: "HEALTH_WEBHOOK_UNCONFIGURED" };

  try {
    const resp = UrlFetchApp.fetch(url, {
      method: "post",
      contentType: "application/json",
      muteHttpExceptions: true,
      headers: { "Authorization": "Bearer " + token },
      payload: JSON.stringify(report)
    });
    return { sent: resp.getResponseCode() === 200, statusCode: resp.getResponseCode() };
  } catch (err) {
    return { sent: false, error: String(err && err.message ? err.message : err) };
  }
}

function syncAllMasterTabsDeclarative(forceAll) {
  const bundle = loadContractAndManifest_();
  const contract = bundle.contract;
  const manifest = bundle.manifest;
  assertAuthorizedGovernanceActor_(contract, "syncAllMasterTabsDeclarative");

  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const activeRepos = manifest.active_repo_full_names || [];
  const manifestById = {};
  for (let i = 0; i < (manifest.tabs || []).length; i++) {
    manifestById[manifest.tabs[i].tab_id] = manifest.tabs[i];
  }

  const results = [];
  const failedTabs = [];
  const tabs = contract.tabs || [];

  for (let i = 0; i < tabs.length; i++) {
    const tabSpec = tabs[i];
    const mEntry = manifestById[tabSpec.tab_id] || {};
    try {
      if (isTabDigestUnchanged_(tabSpec.tab_id, mEntry.sha256, Boolean(forceAll))) {
        results.push({ tab: tabSpec.sheet_name, skipped: true, sha256: mEntry.sha256 });
        continue;
      }
      const payload = fetchHubJsonAtSha_(tabSpec.data_path, bundle.commitSha);
      const execRes = executeDeclarativeTab_(ss, tabSpec, payload, activeRepos);
      SpreadsheetApp.flush();
      recordTabDigest_(tabSpec.tab_id, mEntry.sha256 || payload.sha256);
      results.push(execRes);
    } catch (err) {
      failedTabs.push({
        tab: tabSpec.sheet_name,
        tab_id: tabSpec.tab_id,
        error: String(err && err.message ? err.message : err)
      });
    }
  }

  const summary = {
    ok: failedTabs.length === 0,
    status: failedTabs.length === 0 ? "OK" : "DEGRADED",
    source: "apps-script-declarative-sync",
    commit_sha: bundle.commitSha,
    manifest_sha: manifest.manifest_sha256 || "",
    total_tabs: tabs.length,
    ok_tabs: tabs.length - failedTabs.length,
    failed_tabs: failedTabs,
    results: results
  };
  if (failedTabs.length > 0) {
    summary.health_alert = reportSheetsHealthFailure_(contract, summary);
  }
  return summary;
}

function installTenMinuteMasterSheetTrigger() {
  const bundle = loadContractAndManifest_();
  assertAuthorizedGovernanceActor_(bundle.contract, "installTenMinuteMasterSheetTrigger");
  const managed = {
    syncDiscussionsFromGitHubOneWay: true,
    syncAllMasterTabsOneWay: true,
    syncAllMasterTabsDeclarative: true
  };
  const existing = ScriptApp.getProjectTriggers() || [];
  for (let i = 0; i < existing.length; i++) {
    if (managed[existing[i].getHandlerFunction()]) ScriptApp.deleteTrigger(existing[i]);
  }
  const created = ScriptApp.newTrigger("syncAllMasterTabsDeclarative").timeBased().everyMinutes(10).create();
  return { ok: true, handler: "syncAllMasterTabsDeclarative", intervalMinutes: 10, triggerId: created.getUniqueId() };
}
