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
  const obs = data.observability || {};
  const commandBus = obs.command_bus || {};
  const agentKernel = obs.agent_kernel || {};
  const verification = commandBus.verification || {};
  const hygiene = commandBus.hygiene || {};
  const queue = commandBus.queue || {};
  const controlCenter = data.control_center || {};
  const manifest = controlCenter.manifest || {};
  const manifestServer = manifest.primary_server || {};
  const manifestLatest = controlCenter.latest || {};
  byId("status").textContent = `Online @ ${new Date().toLocaleTimeString()}`;
  byId("cpuCount").textContent = `${sys.cpu_count} cores`;
  byId("memUsage").textContent = `${sys.memory.used_percent}% (${fmtBytes(sys.memory.used_bytes)} / ${fmtBytes(sys.memory.total_bytes)})`;
  byId("diskUsage").textContent = `${sys.disk.used_percent}% (${fmtBytes(sys.disk.used_bytes)} / ${fmtBytes(sys.disk.total_bytes)})`;
  byId("queueCount").textContent = `${data.queue.count} tasks`;
  byId("toolUsage").textContent = `${data.usage.tool_calls_total} events`;
  byId("llmUsage").textContent = `${data.usage.llm_calls_total} calls`;
  byId("economyScore").textContent = `${data.economy.efficiency_score}`;
  byId("strategyCount").textContent = `${data.strategy.active_strategies}`;
  byId("verifiedRuns").textContent = `${verification.verified ?? 0} verified`;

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
  byId("controlPlaneBlock").textContent = JSON.stringify({
    sync_status: obs.sync_status,
    observed_system_status: obs.observed_system_status,
    queue_depth: queue.queue_depth,
    last_event: queue.last_event,
    verified: verification.verified,
    verification_failed: verification.verification_failed,
    legacy_entry_count: hygiene.legacy_entry_count,
    normalization_candidate_count: hygiene.normalization_candidate_count,
    latest_hygiene_report: hygiene.latest_report,
    agent_kernel_available: !!obs.agent_kernel,
    agent_kernel_root: agentKernel.root || null,
    agent_kernel_gateway_reachable: agentKernel.gateway_reachable,
    agent_kernel_local_tools: agentKernel.local_tools || [],
    agent_kernel_gateway_tools: agentKernel.gateway_tools || [],
  }, null, 2);
  byId("controlCenterBlock").textContent = JSON.stringify({
    component: manifest.component || null,
    host: manifestServer.host || null,
    port: manifestServer.port || null,
    api_modules: (manifest.api_modules || []).length,
    runtime_ops: (manifest.runtime_ops || []).length,
    manifest_status: manifestLatest.overall_status || null,
    manifest_checked_at: manifestLatest.updated_at_utc || null,
  }, null, 2);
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
