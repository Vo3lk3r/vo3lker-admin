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

function queueRenderRows(payload) {
  const rows = Array.isArray(payload?.items) ? payload.items : [];
  return rows.map((row) => ({
    id: row.id,
    status: row.status,
    normalized_type: row.normalized_type,
    type: row.type,
    risk: row.risk,
    runner: row.runner,
    guard: row.guard_decision || "-",
    verification: row.verification_mode || "-",
    verification_ok: row.verification_ok,
    execution_ok: row.execution_ok,
    exit_code: row.exit_code,
    created_at: row.created_at,
    ended_at: row.ended_at
  }));
}

function queueRenderSummary(payload) {
  return {
    count: payload?.count ?? 0,
    queued: payload?.queued ?? 0,
    running: payload?.running ?? 0,
    done: payload?.done ?? 0,
    failed: payload?.failed ?? 0,
    blocked: payload?.blocked ?? 0,
    by_status: payload?.by_status ?? {},
    by_normalized_type: payload?.by_normalized_type ?? {},
    latest_cycle: payload?.latest_cycle ?? { available: false }
  };
}

async function queueRefreshJobs() {
  const queuePayload = await queueRequest("/api/queue", { cache: "no-store" }, null);
  if (queuePayload) {
    queueWrite("queueSummaryPanel", queueRenderSummary(queuePayload));
    queueWrite("queueJobsPanel", queueRenderRows(queuePayload));
    return;
  }
  const fallback = await queueRequest("/api/system/queue", { cache: "no-store" }, { error: "queue_endpoint_unavailable" });
  queueWrite("queueSummaryPanel", { error: "queue_summary_unavailable" });
  queueWrite("queueJobsPanel", fallback);
}

async function queueRunAction(actionId) {
  const result = await queueRequest(
    "/api/action",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: actionId, args: {} }),
    },
    { ok: false, error: `${actionId}_unavailable` }
  );
  queueWrite("queueActionResult", result);
  await queueRefreshJobs();
}

async function queueRunWorker() {
  await queueRunAction("queue_worker_once");
}

async function queueRunCycle() {
  await queueRunAction("autopilot_cycle_once");
}

(function initQueueTab() {
  const refreshBtn = document.getElementById("queueRefreshBtn");
  const runBtn = document.getElementById("queueRunWorkerBtn");
  const runCycleBtn = document.getElementById("queueRunCycleBtn");
  if (refreshBtn) refreshBtn.addEventListener("click", async () => queueRefreshJobs());
  if (runBtn) runBtn.addEventListener("click", async () => queueRunWorker());
  if (runCycleBtn) runCycleBtn.addEventListener("click", async () => queueRunCycle());
  queueRefreshJobs();
})();
