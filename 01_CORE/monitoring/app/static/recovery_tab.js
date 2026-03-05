async function recoveryRequest(url, options, fallback) {
  try {
    const response = await fetch(url, options);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) return { ok: false, status: response.status, payload };
    return payload;
  } catch (_err) {
    return fallback;
  }
}

function recoveryWrite(id, payload) {
  const node = document.getElementById(id);
  if (!node) return;
  node.textContent = JSON.stringify(payload, null, 2);
}

async function recoveryRefreshStatus() {
  const [status, runners, queue] = await Promise.all([
    recoveryRequest("/api/status", { cache: "no-store" }, { error: "status_unavailable" }),
    recoveryRequest("/api/runners", { cache: "no-store" }, { error: "runners_unavailable" }),
    recoveryRequest("/api/queue", { cache: "no-store" }, { error: "queue_unavailable" }),
  ]);
  recoveryWrite("recoveryStatusPanel", { status, runners, queue });
}

async function restartDashboard() {
  const stopRes = await recoveryRequest(
    "/api/action",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: "stop_dashboard", args: {} }),
    },
    { ok: false, error: "stop_dashboard_unavailable" }
  );
  const startRes = await recoveryRequest(
    "/api/action",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: "start_dashboard", args: {} }),
    },
    { ok: false, error: "start_dashboard_unavailable" }
  );
  recoveryWrite("recoveryActionResult", { stop: stopRes, start: startRes });
  await recoveryRefreshStatus();
}

async function restartRunners() {
  const result = await recoveryRequest(
    "/api/system/command",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ module: "runner", action: "restart" }),
    },
    { ok: false, error: "runner_restart_unavailable" }
  );
  recoveryWrite("recoveryActionResult", result);
  await recoveryRefreshStatus();
}

(function initRecoveryTab() {
  const restartDashboardBtn = document.getElementById("recoveryRestartDashboardBtn");
  const restartRunnersBtn = document.getElementById("recoveryRestartRunnersBtn");
  const refreshBtn = document.getElementById("recoveryRefreshBtn");

  if (restartDashboardBtn) restartDashboardBtn.addEventListener("click", async () => restartDashboard());
  if (restartRunnersBtn) restartRunnersBtn.addEventListener("click", async () => restartRunners());
  if (refreshBtn) refreshBtn.addEventListener("click", async () => recoveryRefreshStatus());
  recoveryRefreshStatus();
})();
