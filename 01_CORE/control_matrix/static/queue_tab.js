async function queueRequest(url, options, fallback) {
  try {
    const response = await fetch(url, options);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) return fallback;
    return payload;
  } catch (_err) {
    return fallback;
  }
}

function queueWrite(id, payload) {
  const node = document.getElementById(id);
  if (!node) return;
  node.textContent = JSON.stringify(payload, null, 2);
}

async function queueRefreshJobs() {
  const queueRows = await queueRequest("/api/queue", { cache: "no-store" }, null);
  if (queueRows) {
    queueWrite("queueJobsPanel", queueRows);
    return;
  }
  const fallback = await queueRequest("/api/system/queue", { cache: "no-store" }, { error: "queue_endpoint_unavailable" });
  queueWrite("queueJobsPanel", fallback);
}

async function queueRunWorker() {
  const result = await queueRequest(
    "/api/action",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: "queue_worker_once", args: {} }),
    },
    { ok: false, error: "queue_worker_action_unavailable" }
  );
  queueWrite("queueActionResult", result);
  await queueRefreshJobs();
}

(function initQueueTab() {
  const refreshBtn = document.getElementById("queueRefreshBtn");
  const runBtn = document.getElementById("queueRunWorkerBtn");
  if (refreshBtn) refreshBtn.addEventListener("click", async () => queueRefreshJobs());
  if (runBtn) runBtn.addEventListener("click", async () => queueRunWorker());
  queueRefreshJobs();
})();
