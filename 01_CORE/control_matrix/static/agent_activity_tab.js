async function fetchAaJson(url, fallback) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) return fallback;
    return await response.json();
  } catch (_err) {
    return fallback;
  }
}

async function logAaUiAction(action, target) {
  try {
    await fetch("/api/control-matrix/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, target }),
    });
  } catch (_err) {
    // keep UI responsive if log endpoint fails
  }
}

function aaSafeValue(id) {
  const node = document.getElementById(id);
  return node ? String(node.value || "").trim() : "";
}

function aaSetBadges(events) {
  const warnBadge = document.getElementById("aaWarnBadge");
  const errorBadge = document.getElementById("aaErrorBadge");
  if (!warnBadge || !errorBadge) return;
  const now = Date.now();
  let warn = 0;
  let error = 0;
  (Array.isArray(events) ? events : []).forEach((row) => {
    const time = Date.parse(row.time || "");
    if (!Number.isFinite(time)) return;
    if (now - time > 5 * 60 * 1000) return;
    const level = String(row.level || "").toLowerCase();
    if (level === "warn") warn += 1;
    if (level === "error") error += 1;
  });
  warnBadge.textContent = `WARN ${warn}`;
  errorBadge.textContent = `ERROR ${error}`;
}

function aaRenderLogs(events) {
  const node = document.getElementById("aaLogViewer");
  if (!node) return;
  node.textContent = JSON.stringify(events || [], null, 2);
}

function aaEnsureSelection(selectNode, agentIds) {
  const current = selectNode.value;
  const list = Array.isArray(agentIds) ? agentIds : [];
  selectNode.innerHTML = "";
  if (list.length === 0) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "no logs";
    selectNode.appendChild(opt);
    return "";
  }
  list.forEach((agentId) => {
    const opt = document.createElement("option");
    opt.value = agentId;
    opt.textContent = agentId;
    selectNode.appendChild(opt);
  });
  if (current && list.includes(current)) {
    selectNode.value = current;
    return current;
  }
  selectNode.value = list[0];
  return list[0];
}

async function refreshAgentActivityTab() {
  const selectNode = document.getElementById("aaAgentSelect");
  if (!selectNode) return;

  const listPayload = await fetchAaJson("/api/agents/activity/list", { agent_ids: [] });
  const selected = aaEnsureSelection(selectNode, listPayload.agent_ids || []);
  if (!selected) {
    aaRenderLogs([]);
    aaSetBadges([]);
    return;
  }

  const search = encodeURIComponent(aaSafeValue("aaSearch"));
  const url = `/api/agents/activity?agent_id=${encodeURIComponent(selected)}&lines=200&search=${search}`;
  const activity = await fetchAaJson(url, { events: [] });
  const events = activity.events || [];
  aaRenderLogs(events);
  aaSetBadges(events);
}

function setupAgentActivityTab() {
  const refreshBtn = document.getElementById("aaRefreshBtn");
  const selectNode = document.getElementById("aaAgentSelect");
  const searchNode = document.getElementById("aaSearch");
  if (!refreshBtn || !selectNode || !searchNode) return;

  refreshBtn.addEventListener("click", async () => {
    await logAaUiAction("agent_activity_refresh_click", aaSafeValue("aaAgentSelect"));
    await refreshAgentActivityTab();
  });
  selectNode.addEventListener("change", async () => {
    await logAaUiAction("agent_activity_select_change", aaSafeValue("aaAgentSelect"));
    await refreshAgentActivityTab();
  });
  searchNode.addEventListener("change", async () => {
    await logAaUiAction("agent_activity_search_change", aaSafeValue("aaSearch"));
    await refreshAgentActivityTab();
  });
}

setupAgentActivityTab();
refreshAgentActivityTab();
setInterval(refreshAgentActivityTab, 3000);
