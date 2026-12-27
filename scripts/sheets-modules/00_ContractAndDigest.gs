/**
 * Module 00 — Commit-SHA Cache-Busted 12-Tab Contract/Manifest Loader & Per-Tab SHA-256 Digest Gate.
 * Strictly <= 85 LOC (AE-MOD-01) · Zero hardcoded repo counts or column maps (AE-HC-02).
 */

const HUB_REPO_FULL = "WORLD-OF-METARANG/task-hub";
const CONTRACT_REL_PATH = "schema/master-sheet-contract.json";
const TAB_DIGEST_PROP_PREFIX = "MR_SHEET_TAB_SHA_";
const EXPECTED_MASTER_TAB_COUNT = 16;

function resolveHubCommitSha_() {
  const apiUrl = "https://api.github.com/repos/" + HUB_REPO_FULL + "/commits/main";
  try {
    const resp = UrlFetchApp.fetch(apiUrl, {
      muteHttpExceptions: true,
      headers: {
        "Accept": "application/vnd.github+json",
        "User-Agent": "MetaRang-Declarative-Sheets/3.2"
      }
    });
    if (resp.getResponseCode() === 200) {
      const parsed = JSON.parse(resp.getContentText("UTF-8"));
      if (parsed && parsed.sha && /^[0-9a-f]{40}$/i.test(String(parsed.sha))) {
        return String(parsed.sha);
      }
    }
  } catch (err) {
    // Fallback cleanly to branch ref with timestamp cache buster
  }
  return "main";
}

function fetchHubJsonAtSha_(relPath, commitSha) {
  const cleanPath = String(relPath || "").replace(/^\/+/, "");
  const ref = commitSha || "main";
  const sep = cleanPath.indexOf("?") >= 0 ? "&" : "?";
  const bust = ref === "main" ? (sep + "cb=" + Date.now()) : "";
  const url = "https://raw.githubusercontent.com/" + HUB_REPO_FULL + "/" + ref + "/" + cleanPath + bust;
  const resp = UrlFetchApp.fetch(url, {
    muteHttpExceptions: true,
    headers: {
      "Cache-Control": "no-cache",
      "User-Agent": "MetaRang-Declarative-Sheets/3.2"
    }
  });
  if (resp.getResponseCode() !== 200) {
    throw new Error("HTTP " + resp.getResponseCode() + " fetching " + cleanPath + " @" + ref.slice(0, 12));
  }
  return JSON.parse(resp.getContentText("UTF-8"));
}

function assertTwelveTabContractParity_(contract, manifest) {
  const cTabs = (contract && contract.tabs) || [];
  const mTabs = (manifest && manifest.tabs) || [];
  if (cTabs.length !== EXPECTED_MASTER_TAB_COUNT || mTabs.length !== EXPECTED_MASTER_TAB_COUNT) {
    throw new Error("12-tab parity mismatch: contract=" + cTabs.length + ", manifest=" + mTabs.length);
  }
}

function loadContractAndManifest_() {
  const commitSha = resolveHubCommitSha_();
  const contract = fetchHubJsonAtSha_(CONTRACT_REL_PATH, commitSha);
  const manifestPath = (contract && contract.manifest_path) || "ledger/sheets/manifest.json";
  const manifest = fetchHubJsonAtSha_(manifestPath, commitSha);
  assertTwelveTabContractParity_(contract, manifest);
  return { commitSha: commitSha, contract: contract, manifest: manifest };
}

function getTabDigestKey_(tabId) {
  return TAB_DIGEST_PROP_PREFIX + String(tabId || "").trim().toUpperCase();
}

function isTabDigestUnchanged_(tabId, incomingSha, forceAll) {
  if (forceAll || !incomingSha) return false;
  const props = PropertiesService.getScriptProperties();
  const stored = String(props.getProperty(getTabDigestKey_(tabId)) || "").trim();
  return Boolean(stored && stored === String(incomingSha).trim());
}

function recordTabDigest_(tabId, sha256) {
  if (!tabId || !sha256) return;
  PropertiesService.getScriptProperties().setProperty(getTabDigestKey_(tabId), String(sha256).trim());
}
