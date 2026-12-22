/**
 * WORLD-OF-METARANG Task Hub — Legacy Apps Script Compatibility Stub (<= 30 LOC, AE-MOD-01).
 * DEPRECATED: Canonical modular Apps Script runtime lives in `scripts/sheets-modules/00..06_*.gs`.
 * Every entry point delegates directly to the modular handlers without duplicating fetch/write logic.
 */

function onOpen() {
  if (typeof onOpenMasterHub === "function") return onOpenMasterHub();
  throw new Error("Load scripts/sheets-modules/00..06_*.gs before calling onOpen().");
}

function publishReadyTasks() {
  if (typeof publishApprovedTasks === "function") return publishApprovedTasks();
  throw new Error("Load scripts/sheets-modules/05_ControlMenuAndPublish.gs.");
}

function syncTemplateSchema() {
  if (typeof syncTemplateSchemaFromSheet === "function") return syncTemplateSchemaFromSheet();
  if (typeof syncAllTenMasterTabs === "function") return syncAllTenMasterTabs();
  throw new Error("Load scripts/sheets-modules/04_OrchestratorAndHealth.gs.");
}

function dispatchDueTasks() {
  if (typeof dispatchDueTasksFromSheet === "function") return dispatchDueTasksFromSheet();
  throw new Error("Load scripts/sheets-modules/06_DispatchAndWebhookBridge.gs.");
}
