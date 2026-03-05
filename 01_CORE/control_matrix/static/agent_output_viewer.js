async function fetchAovJson(url, fallback) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) return fallback;
    return await response.json();
  } catch (_err) {
    return fallback;
  }
}

async function logAovUiAction(action, target) {
  try {
    await fetch("/api/control-matrix/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, target }),
    });
  } catch (_err) {
    // ignore logging errors in UI
  }
}

function aovSetPreview(text) {
  const node = document.getElementById("aovPreview");
  if (!node) return;
  node.textContent = text;
}

function aovSelectedAgent() {
  const node = document.getElementById("aovAgentSelect");
  if (!node) return "";
  return String(node.value || "").trim();
}

function aovFormatFileItem(row) {
  const modified = String(row.modified || "");
  const size = Number(row.size || 0);
  return `${row.relative_path} (${size} B, ${modified})`;
}

function aovApplySearch() {
  const searchNode = document.getElementById("aovSearch");
  const previewNode = document.getElementById("aovPreview");
  if (!searchNode || !previewNode) return;
  const query = String(searchNode.value || "").trim().toLowerCase();
  if (!query) return;
  const source = previewNode.textContent || "";
  const lines = source.split("\n");
  const matched = lines.filter((line) => line.toLowerCase().includes(query));
  if (matched.length > 0) {
    previewNode.textContent = matched.join("\n");
  }
}

async function aovLoadAgents() {
  const selectNode = document.getElementById("aovAgentSelect");
  if (!selectNode) return;
  const data = await fetchAovJson("/api/agents", { agents: [] });
  const ids = Array.isArray(data.agents) ? data.agents.map((row) => row.agent_id).filter(Boolean) : [];
  const current = String(selectNode.value || "");
  selectNode.innerHTML = "";
  if (ids.length === 0) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "no agents";
    selectNode.appendChild(opt);
    return;
  }
  ids.forEach((agentId) => {
    const opt = document.createElement("option");
    opt.value = agentId;
    opt.textContent = agentId;
    selectNode.appendChild(opt);
  });
  if (current && ids.includes(current)) {
    selectNode.value = current;
  }
}

async function aovReadFile(agentId, relativePath) {
  const url = `/api/agents/outputs/read?agent_id=${encodeURIComponent(agentId)}&path=${encodeURIComponent(relativePath)}`;
  const data = await fetchAovJson(url, { content: "read_failed" });
  aovSetPreview(String(data.content || "read_failed"));
}

async function aovRefreshFileList() {
  const agentId = aovSelectedAgent();
  const listNode = document.getElementById("aovFileList");
  if (!listNode) return;
  if (!agentId) {
    listNode.innerHTML = "<div class='aov-file-item'>No agent selected.</div>";
    return;
  }
  const url = `/api/agents/outputs/list?agent_id=${encodeURIComponent(agentId)}`;
  const data = await fetchAovJson(url, { files: [] });
  const rows = Array.isArray(data.files) ? data.files : [];
  listNode.innerHTML = "";
  if (rows.length === 0) {
    listNode.innerHTML = "<div class='aov-file-item'>No files found.</div>";
    aovSetPreview("No preview available.");
    return;
  }
  rows.forEach((row) => {
    const button = document.createElement("button");
    button.className = "aov-file-item";
    button.textContent = aovFormatFileItem(row);
    button.addEventListener("click", async () => {
      await logAovUiAction("agent_outputs_file_open", `${agentId}:${row.relative_path}`);
      await aovReadFile(agentId, row.relative_path);
      aovApplySearch();
    });
    listNode.appendChild(button);
  });
}

function setupAgentOutputViewer() {
  const refreshBtn = document.getElementById("aovRefreshBtn");
  const selectNode = document.getElementById("aovAgentSelect");
  const searchNode = document.getElementById("aovSearch");
  if (!refreshBtn || !selectNode || !searchNode) return;

  refreshBtn.addEventListener("click", async () => {
    await logAovUiAction("agent_outputs_refresh_click", aovSelectedAgent());
    await aovRefreshFileList();
  });
  selectNode.addEventListener("change", async () => {
    await logAovUiAction("agent_outputs_select_change", aovSelectedAgent());
    await aovRefreshFileList();
  });
  searchNode.addEventListener("input", () => {
    aovApplySearch();
  });
}

async function initAgentOutputViewer() {
  await aovLoadAgents();
  setupAgentOutputViewer();
  await aovRefreshFileList();
}

initAgentOutputViewer();
setInterval(aovLoadAgents, 10000);
