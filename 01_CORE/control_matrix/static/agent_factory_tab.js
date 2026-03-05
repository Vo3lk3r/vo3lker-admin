async function fetchAfJson(url, fallback) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) {
      return fallback;
    }
    return await response.json();
  } catch (_err) {
    return fallback;
  }
}

async function logAfUiAction(action, target) {
  try {
    await fetch("/api/control-matrix/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, target }),
    });
  } catch (_err) {
    // Do not interrupt UI action handling on log write failures.
  }
}

function afSetActionResult(payload) {
  const node = document.getElementById("afActionResult");
  if (!node) {
    return;
  }
  node.textContent = typeof payload === "string" ? payload : JSON.stringify(payload, null, 2);
}

function fillTable(tableId, rows, keys) {
  const table = document.getElementById(tableId);
  if (!table) {
    return;
  }
  const body = table.querySelector("tbody");
  if (!body) {
    return;
  }
  body.innerHTML = "";
  if (!Array.isArray(rows) || rows.length === 0) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = keys.length;
    td.textContent = "no data";
    tr.appendChild(td);
    body.appendChild(tr);
    return;
  }
  rows.forEach((row) => {
    const tr = document.createElement("tr");
    keys.forEach((key) => {
      const td = document.createElement("td");
      const value = row && row[key] !== undefined && row[key] !== null ? row[key] : "";
      td.textContent = String(value);
      tr.appendChild(td);
    });
    body.appendChild(tr);
  });
}

function updateAfGuardianBadge(statusPayload) {
  const badge = document.getElementById("afGuardianBadge");
  if (!badge) {
    return;
  }
  if (!statusPayload || typeof statusPayload !== "object" || !("quarantine_enabled" in statusPayload)) {
    badge.className = "af-badge unknown";
    badge.textContent = "UNKNOWN";
    return;
  }
  const enabled = !!statusPayload.quarantine_enabled;
  badge.className = enabled ? "af-badge on" : "af-badge off";
  badge.textContent = enabled ? "ON" : "OFF";
}

async function refreshAgentFactoryTab() {
  const [requests, registry, guardianStatus] = await Promise.all([
    fetchAfJson("/api/agents/requests", { requests: [] }),
    fetchAfJson("/api/agents", { agents: [] }),
    fetchAfJson("/api/guardian/status", null),
  ]);

  fillTable("afRequestsTable", requests.requests || [], ["request_id", "agent_name", "role", "status"]);
  fillTable("afRegistryTable", registry.agents || [], ["agent_id", "role", "status", "version"]);
  updateAfGuardianBadge(guardianStatus);
}

async function postAfAction(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  let data = {};
  try {
    data = await response.json();
  } catch (_err) {
    data = { ok: false, error: "invalid_json_response" };
  }
  if (!response.ok) {
    throw new Error(data.error || data.detail || JSON.stringify(data));
  }
  return data;
}

function setupAgentFactoryButtons() {
  const buildBtn = document.getElementById("afBuildBtn");
  const deployBtn = document.getElementById("afDeployBtn");
  const stopBtn = document.getElementById("afStopBtn");
  const refreshBtn = document.getElementById("afRefreshBtn");
  const requestInput = document.getElementById("afBuildRequestId");
  const agentInput = document.getElementById("afAgentId");

  if (!buildBtn || !deployBtn || !stopBtn || !refreshBtn || !requestInput || !agentInput) {
    return;
  }

  buildBtn.addEventListener("click", async () => {
    const requestId = requestInput.value.trim();
    if (!requestId) {
      afSetActionResult({ ok: false, error: "request_id_required" });
      return;
    }
    await logAfUiAction("agent_factory_build_click", requestId);
    try {
      const result = await postAfAction("/api/agents/build", { request_id: requestId });
      afSetActionResult(result);
    } catch (err) {
      afSetActionResult({ ok: false, error: err.message });
    }
    await refreshAgentFactoryTab();
  });

  deployBtn.addEventListener("click", async () => {
    const agentId = agentInput.value.trim();
    if (!agentId) {
      afSetActionResult({ ok: false, error: "agent_id_required" });
      return;
    }
    await logAfUiAction("agent_factory_deploy_click", agentId);
    try {
      const result = await postAfAction("/api/agents/deploy", { agent_id: agentId });
      afSetActionResult(result);
    } catch (err) {
      afSetActionResult({ ok: false, error: err.message });
    }
    await refreshAgentFactoryTab();
  });

  stopBtn.addEventListener("click", async () => {
    const agentId = agentInput.value.trim();
    if (!agentId) {
      afSetActionResult({ ok: false, error: "agent_id_required" });
      return;
    }
    await logAfUiAction("agent_factory_stop_click", agentId);
    try {
      const result = await postAfAction("/api/agents/stop", { agent_id: agentId });
      afSetActionResult(result);
    } catch (err) {
      afSetActionResult({ ok: false, error: err.message });
    }
    await refreshAgentFactoryTab();
  });

  refreshBtn.addEventListener("click", async () => {
    await logAfUiAction("agent_factory_refresh_click", "tables");
    await refreshAgentFactoryTab();
    afSetActionResult("refreshed");
  });
}

setupAgentFactoryButtons();
refreshAgentFactoryTab();
setInterval(refreshAgentFactoryTab, 3000);
