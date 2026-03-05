const byId = (id) => document.getElementById(id);

function fmtBytes(bytes) {
  if (!bytes || bytes < 0) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let value = bytes;
  let idx = 0;
  while (value >= 1024 && idx < units.length - 1) {
    value /= 1024;
    idx += 1;
  }
  return `${value.toFixed(1)} ${units[idx]}`;
}

function fillRows(targetId, rows, cols) {
  const body = byId(targetId);
  if (!rows || rows.length === 0) {
    body.innerHTML = `<tr><td colspan="${cols}">No data</td></tr>`;
    return;
  }
  body.innerHTML = rows.join("");
}

function toLocal(iso) {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString();
}

async function fetchDashboard() {
  const res = await fetch("/api/dashboard", { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function render(data) {
  const sys = data.metrics.system;
  byId("status").textContent = `Online @ ${new Date().toLocaleTimeString()}`;
  byId("cpuCount").textContent = `${sys.cpu_count} cores`;
  byId("memUsage").textContent = `${sys.memory.used_percent}% (${fmtBytes(sys.memory.used_bytes)} / ${fmtBytes(sys.memory.total_bytes)})`;
  byId("diskUsage").textContent = `${sys.disk.used_percent}% (${fmtBytes(sys.disk.used_bytes)} / ${fmtBytes(sys.disk.total_bytes)})`;
  byId("queueCount").textContent = `${data.queue.count} tasks`;
  byId("toolUsage").textContent = `${data.usage.tool_calls_total} events`;
  byId("llmUsage").textContent = `${data.usage.llm_calls_total} calls`;
  byId("economyScore").textContent = `${data.economy.efficiency_score}`;
  byId("strategyCount").textContent = `${data.strategy.active_strategies}`;

  fillRows(
    "agentRows",
    data.agents.agents.map((a) => `<tr><td>${a.agent}</td><td>${a.state}</td><td>${a.source}</td><td>${toLocal(a.last_update)}</td></tr>`),
    4
  );

  fillRows(
    "workflowRows",
    data.workflows.workflows.slice(0, 50).map((w) => `<tr><td>${w.name}</td><td>${w.status}</td><td>${toLocal(w.last_update)}</td></tr>`),
    3
  );

  fillRows(
    "queueRows",
    data.queue.tasks.slice(0, 50).map((t) => `<tr><td>${t.task}</td><td>${t.state}</td><td>${toLocal(t.last_update)}</td></tr>`),
    3
  );

  byId("economyBlock").textContent = JSON.stringify(data.economy, null, 2);
  byId("strategyBlock").textContent = JSON.stringify(data.strategy, null, 2);
  byId("errorCount").textContent = `${data.logs.errors}`;
  byId("logBlock").textContent = data.logs.lines.join("\n");
}

async function refresh() {
  try {
    const data = await fetchDashboard();
    render(data);
  } catch (err) {
    byId("status").textContent = `Offline: ${err.message}`;
  }
}

refresh();
setInterval(refresh, 4000);
