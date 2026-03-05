async function runnerRequest(url, options, fallback) {
  try {
    const response = await fetch(url, options);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) return { ok: false, status: response.status, payload };
    return payload;
  } catch (_err) {
    return fallback;
  }
}

function runnerWrite(id, payload) {
  const node = document.getElementById(id);
  if (!node) return;
  node.textContent = JSON.stringify(payload, null, 2);
}

async function runnerRefreshStatus() {
  const primary = await runnerRequest("/api/runners", { cache: "no-store" }, null);
  if (primary) {
    runnerWrite("runnerStatusPanel", primary);
    return;
  }
  const fallback = await runnerRequest("/api/system/agents", { cache: "no-store" }, { error: "runner_status_unavailable" });
  runnerWrite("runnerStatusPanel", fallback);
}

async function runnerCommand(action) {
  const result = await runnerRequest(
    "/api/system/command",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ module: "runner", action }),
    },
    { ok: false, error: "runner_command_unavailable", action }
  );
  runnerWrite("runnerActionResult", result);
  await runnerRefreshStatus();
}

(function initRunnerTab() {
  const startBtn = document.getElementById("runnerStartBtn");
  const stopBtn = document.getElementById("runnerStopBtn");
  const statusBtn = document.getElementById("runnerStatusBtn");
  if (startBtn) startBtn.addEventListener("click", async () => runnerCommand("start"));
  if (stopBtn) stopBtn.addEventListener("click", async () => runnerCommand("stop"));
  if (statusBtn) statusBtn.addEventListener("click", async () => runnerRefreshStatus());
  runnerRefreshStatus();
})();
