/**
 * Module 01 — Dual-Whitelist Security Guards & 12-Tab Protection Lock Manager.
 * Authorizes BOTH owner_email and service_account_email from ScriptProperties while keeping
 * P2:P on Remediation_Waves, B1/G4:H13 on Inquiry_Prompt_Bench, and P2:U on Discussions_Queue unprotected.
 */

function cleanPropEmail_(raw) {
  return String(raw || "").trim().replace(/^["']+|["']+$/g, "").trim().toLowerCase();
}

function getDualWhitelistEmails_(contract) {
  const sec = (contract && contract.security_policy) || {};
  const props = PropertiesService.getScriptProperties();
  const ownerKey = sec.owner_property_key || "OWNER_EMAIL";
  const saKey = sec.service_account_property_key || "SERVICE_ACCOUNT_EMAIL";
  const ownerEmail = cleanPropEmail_(props.getProperty(ownerKey) || sec.default_owner_email || "");
  const saEmail = cleanPropEmail_(props.getProperty(saKey) || "");
  const list = [];
  if (ownerEmail) list.push(ownerEmail);
  if (saEmail && list.indexOf(saEmail) < 0) list.push(saEmail);
  return { ownerEmail: ownerEmail, serviceAccountEmail: saEmail, editors: list };
}

function assertDualWhitelistConfigured_(wl, actionName) {
  if (!wl || !wl.ownerEmail || !wl.serviceAccountEmail) {
    throw new Error(
      "Dual-Whitelist misconfigured for " + String(actionName || "sheets-op") +
      ": both OWNER_EMAIL and SERVICE_ACCOUNT_EMAIL are required in ScriptProperties."
    );
  }
}

function assertAuthorizedGovernanceActor_(contract, actionName) {
  const wl = getDualWhitelistEmails_(contract);
  assertDualWhitelistConfigured_(wl, actionName);
  const active = cleanPropEmail_(Session.getActiveUser().getEmail());
  const effective = cleanPropEmail_(Session.getEffectiveUser().getEmail());
  const actor = active || effective;
  const ok = Boolean(
    actor && (wl.editors.indexOf(actor) >= 0 || (effective && wl.editors.indexOf(effective) >= 0))
  );
  if (!ok) {
    throw new Error(
      "Access denied for " + String(actionName || "sheets-op") +
      ": actor (" + (actor || "unknown") + ") is not in Dual-Whitelist [" + wl.editors.join(", ") + "]."
    );
  }
  return wl;
}

function applyTabDualWhitelistProtection_(sheet, tabSpec, contract) {
  const wl = getDualWhitelistEmails_(contract);
  assertDualWhitelistConfigured_(wl, "applyTabDualWhitelistProtection");
  const protTypes = [SpreadsheetApp.ProtectionType.SHEET];
  if (SpreadsheetApp.ProtectionType && SpreadsheetApp.ProtectionType.RANGE) {
    protTypes.push(SpreadsheetApp.ProtectionType.RANGE);
  }
  for (let t = 0; t < protTypes.length; t++) {
    const existing = sheet.getProtections(protTypes[t]) || [];
    for (let i = 0; i < existing.length; i++) {
      if (existing[i].canEdit()) existing[i].remove();
    }
  }
  const desc = "WORLD-OF-METARANG Dual-Whitelist Lock [" + tabSpec.sheet_name + "]";
  const prot = sheet.protect().setDescription(desc);

  if (tabSpec.unprotected_a1) {
    const maxRows = Math.max(sheet.getMaxRows(), 2);
    const parts = String(tabSpec.unprotected_a1).split(",");
    const ranges = [];
    for (let p = 0; p < parts.length; p++) {
      const part = parts[p].trim();
      if (part) ranges.push(sheet.getRange(part.replace(/(\d+):([A-Z]+)$/i, "$1:$2" + maxRows)));
    }
    if (ranges.length > 0) prot.setUnprotectedRanges(ranges);
  }

  const currentEditors = prot.getEditors() || [];
  const removable = currentEditors.filter(function (u) {
    const em = cleanPropEmail_(u.getEmail());
    return wl.editors.indexOf(em) < 0;
  });
  if (removable.length > 0) prot.removeEditors(removable);
  for (let j = 0; j < wl.editors.length; j++) {
    prot.addEditor(wl.editors[j]);
  }
  if (prot.canDomainEdit()) prot.setDomainEdit(false);

  return {
    tab: tabSpec.sheet_name,
    mode: tabSpec.protection_mode || "DUAL_WHITELIST_LOCK",
    authorizedEditors: wl.editors
  };
}

function authorizeServiceAccountAndLockAllTabs() {
  const bundle = loadContractAndManifest_();
  const contract = bundle.contract;
  assertAuthorizedGovernanceActor_(contract, "authorizeServiceAccountAndLockAllTabs");
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const tabs = (contract && contract.tabs) || [];
  const results = [];
  for (let i = 0; i < tabs.length; i++) {
    const tabSpec = tabs[i];
    const sheet = ss.getSheetByName(tabSpec.sheet_name) || ss.insertSheet(tabSpec.sheet_name);
    const minCols = Math.max((tabSpec.headers || []).length, 1);
    if (sheet.getMaxColumns() < minCols) {
      sheet.insertColumnsAfter(sheet.getMaxColumns(), minCols - sheet.getMaxColumns());
    }
    results.push(applyTabDualWhitelistProtection_(sheet, tabSpec, contract));
  }
  SpreadsheetApp.flush();
  return { ok: true, lockedCount: results.length, tabs: results };
}
