async function fetchKpiJson(url, fallback) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) return fallback;
    return await response.json();
  } catch (_err) {
    return fallback;
  }
}

async function logKpiUiAction(action, target) {
  try {
    await fetch("/api/control-matrix/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, target }),
    });
  } catch (_err) {
    // keep dashboard responsive
  }
}

function renderKpiTable(rows) {
  const table = document.getElementById("kpiTable");
  if (!table) return;
  const body = table.querySelector("tbody");
  if (!body) return;
  body.innerHTML = "";
  const list = Array.isArray(rows) ? rows : [];
  if (list.length === 0) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 6;
    td.textContent = "no kpi data";
    tr.appendChild(td);
    body.appendChild(tr);
    return;
  }
  list.forEach((row) => {
    const tr = document.createElement("tr");
    const values = [
      row.agent_id || "",
      row.status || "",
      row.outputs_per_day ?? 0,
      row.errors_per_day ?? 0,
      row.last_active_time || "",
      `${Math.round((Number(row.uptime_estimate || 0) * 100))}%`,
    ];
    values.forEach((value) => {
      const td = document.createElement("td");
      td.textContent = String(value);
      tr.appendChild(td);
    });
    body.appendChild(tr);
  });
}

async function refreshKpiTab(logAction) {
  const payload = await fetchKpiJson("/api/agents/kpi", { generated_at: "", agents: [] });
  const gen = document.getElementById("kpiGeneratedAt");
  if (gen) {
    const agentCount = Array.isArray(payload.agents) ? payload.agents.length : 0;
    gen.textContent = JSON.stringify({ generated_at: payload.generated_at || "", agents: agentCount }, null, 2);
  }
  renderKpiTable(payload.agents || []);
  if (logAction) {
    await logKpiUiAction("agent_kpi_refresh", "auto");
  }
}

refreshKpiTab(true);
setInterval(() => {
  refreshKpiTab(true);
}, 10000);
