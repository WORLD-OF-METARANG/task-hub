// WORLD-OF-METARANG Phase 5: Auto-Sync Issues & PRs to Master + Specialized GitHub Projects v2

function classifyRepo(repoName) {
  const r = (repoName || "").toLowerCase();
  if (/(uniswap|token|psc|psd|contract|blockchain|citizen-level|hadetasar|web3|dao)/.test(r)) {
    return { subKey: "web3", domain: "Web3 & Blockchain" };
  }
  if (/(model3d|unity|ariana|3d|world|multiverse|vod|blender)/.test(r)) {
    return { subKey: "3d_ariana", domain: "3D & Unity" };
  }
  if (/(mcp|ai|algo|npc|agent|translator|llm)/.test(r)) {
    return { subKey: "ai_algo", domain: "AI & Agents" };
  }
  if (/(map|gis|geo|meli-map)/.test(r)) {
    return { subKey: "core_gis", domain: "GIS & Maps" };
  }
  if (/(front|react|next|ui|web|portal)/.test(r)) {
    return { subKey: "core_gis", domain: "Frontend & UX" };
  }
  if (/(task-hub|media|gov|doc|discussion|meta-org)/.test(r)) {
    return { subKey: "gov_media", domain: "Governance & Media" };
  }
  return { subKey: "core_gis", domain: "Backend & Infra" };
}

function inferStatus(event, payload) {
  const action = payload.action;
  if (event === "pull_request") {
    if (action === "closed") return payload.pull_request?.merged ? "Done / Deployed" : "Backlog";
    return payload.pull_request?.draft ? "In Progress" : "In Review / QA";
  }
  if (event === "issues") {
    if (action === "closed") return "Done / Deployed";
    if (action === "assigned") return "In Progress";
    if ((payload.issue?.labels || []).some((l) => (l.name || "").toLowerCase() === "status:approved")) return "Planned";
    return "Backlog";
  }
  return "Backlog";
}

function inferPriorityAndType(labels) {
  const names = (labels || []).map((l) => (l.name || "").toLowerCase());
  let priority = "Medium";
  if (names.some((n) => n.includes("critical") || n.includes("urgent") || n.includes("p0"))) priority = "Critical";
  else if (names.some((n) => n.includes("high") || n.includes("p1"))) priority = "High";
  else if (names.some((n) => n.includes("low") || n.includes("p3"))) priority = "Low";

  let type = "Feature";
  if (names.some((n) => n.includes("bug") || n.includes("fix"))) type = "Bugfix";
  else if (names.some((n) => n.includes("algo"))) type = "Algorithm";
  else if (names.some((n) => n.includes("security") || n.includes("audit"))) type = "Security Audit";
  else if (names.some((n) => n.includes("research") || n.includes("rfc"))) type = "Research";
  else if (names.some((n) => n.includes("infra") || n.includes("devops") || n.includes("ci"))) type = "Infrastructure";

  return { priority, type };
}

async function addItemAndSetFields(env, helpers, projCfg, contentNodeId, fieldValues) {
  const addMutation = `
    mutation($projectId: ID!, $contentId: ID!) {
      addProjectV2ItemById(input: { projectId: $projectId, contentId: $contentId }) {
        item { id }
      }
    }
  `;
  const addRes = await helpers.ghGraphQL(env, addMutation, {
    projectId: projCfg.id,
    contentId: contentNodeId,
  });
  const itemId = addRes?.addProjectV2ItemById?.item?.id;
  if (!itemId) return null;

  const updMutation = `
    mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $optionId: String!) {
      updateProjectV2ItemFieldValue(input: {
        projectId: $projectId,
        itemId: $itemId,
        fieldId: $fieldId,
        value: { singleSelectOptionId: $optionId }
      }) {
        projectV2Item { id }
      }
    }
  `;

  for (const [fieldName, optName] of Object.entries(fieldValues)) {
    const fCfg = projCfg.fields?.[fieldName];
    const optId = fCfg?.options?.[optName];
    if (fCfg?.id && optId) {
      await helpers.ghGraphQL(env, updMutation, {
        projectId: projCfg.id,
        itemId,
        fieldId: fCfg.id,
        optionId: optId,
      });
    }
  }
  return itemId;
}

export async function handleProjectWebhookEvent(event, payload, env, helpers) {
  if (event !== "issues" && event !== "pull_request") return null;
  const allowedActions = ["opened", "reopened", "closed", "ready_for_review", "assigned", "labeled"];
  if (!allowedActions.includes(payload.action)) return null;

  const item = event === "issues" ? payload.issue : payload.pull_request;
  const contentNodeId = item?.node_id;
  const repoName = payload.repository?.name;
  if (!contentNodeId || !repoName) return null;

  let projectsCfg;
  try {
    const cfgFile = await helpers.getRepoFile(env, env.HUB_REPO, "config/projects-v2.json", env.HUB_BRANCH);
    projectsCfg = JSON.parse(cfgFile.text).projects;
  } catch (err) {
    console.error("Failed to load config/projects-v2.json:", err.message);
    return null;
  }

  const { subKey, domain } = classifyRepo(repoName);
  const status = inferStatus(event, payload);
  const { priority, type } = inferPriorityAndType(item.labels);

  const fieldValues = {
    Status: status,
    Domain: domain,
    Priority: priority,
    "Deliverable Type": type,
  };

  const synced = [];
  for (const key of ["master", subKey]) {
    const pCfg = projectsCfg[key];
    if (pCfg) {
      const id = await addItemAndSetFields(env, helpers, pCfg, contentNodeId, fieldValues);
      if (id) synced.push(key);
    }
  }

  return { synced_projects: synced, status, domain };
}
