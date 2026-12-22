/**
 * Module 01 — Dual-Whitelist Security Guards & 10-Tab Protection Lock Manager.
 * Authorizes BOTH owner_email and service_account_email from ScriptProperties while keeping
 * human media editors restricted to P2:U on Discussions_Queue and public links Commenter-only.
 */

function getDualWhitelistEmails_(contract) {
  const sec = (contract && contract.security_policy) || {};
  const props = PropertiesService.getScriptProperties();
  const ownerKey = sec.owner_property_key || "OWNER_EMAIL";
  const saKey = sec.service_account_property_key || "SERVICE_ACCOUNT_EMAIL";
  const ownerEmail = String(props.getProperty(ownerKey) || sec.default_owner_email || "").trim().toLowerCase();
  const saEmail = String(props.getProperty(saKey) || "").trim().toLowerCase();
  const list = [];
  if (ownerEmail) list.push(ownerEmail);
  if (saEmail && list.indexOf(saEmail) < 0) list.push(saEmail);
  return { ownerEmail: ownerEmail, serviceAccountEmail: saEmail, editors: list };
}

function assertAuthorizedGovernanceActor_(contract, actionName) {
  const wl = getDualWhitelistEmails_(contract);
  const active = String(Session.getActiveUser().getEmail() || "").trim().toLowerCase();
  const effective = String(Session.getEffectiveUser().getEmail() || "").trim().toLowerCase();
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
  const existing = sheet.getProtections(SpreadsheetApp.ProtectionType.SHEET) || [];
  for (let i = 0; i < existing.length; i++) {
    if (existing[i].canEdit()) existing[i].remove();
  }
  const desc = "WORLD-OF-METARANG Dual-Whitelist Lock [" + tabSpec.sheet_name + "]";
  const prot = sheet.protect().setDescription(desc);

  if (tabSpec.protection_mode === "SOCIAL_6COL_EXCEPTION" && tabSpec.unprotected_a1) {
    const maxRows = Math.max(sheet.getMaxRows(), 2);
    const rangeA1 = String(tabSpec.unprotected_a1).replace(/(\d+):([A-Z]+)$/i, "$1:$2" + maxRows);
    prot.setUnprotectedRanges([sheet.getRange(rangeA1)]);
  }

  const currentEditors = prot.getEditors() || [];
  const removable = currentEditors.filter(function (u) {
    const em = String(u.getEmail() || "").trim().toLowerCase();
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
