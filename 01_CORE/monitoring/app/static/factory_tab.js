async function factoryRequest(url, options, fallback) {
  try {
    const response = await fetch(url, options);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) return fallback;
    return payload;
  } catch (_err) {
    return fallback;
  }
}

function factoryWrite(id, payload) {
  const node = document.getElementById(id);
  if (!node) return;
  node.textContent = JSON.stringify(payload, null, 2);
}

async function factoryRefresh() {
  const [lastRun, kpi] = await Promise.all([
    factoryRequest("/api/factory/last", { cache: "no-store" }, { error: "factory_last_unavailable" }),
    factoryRequest("/api/factory/kpi", { cache: "no-store" }, { error: "factory_kpi_unavailable" }),
  ]);
  factoryWrite("factoryLastRunPanel", { lastRun, kpi });
}

async function factoryRunTopic() {
  const inputNode = document.getElementById("factoryTopicInput");
  const topic = inputNode ? String(inputNode.value || "").trim() : "";
  if (!topic) {
    factoryWrite("factoryActionResult", { ok: false, error: "topic_required" });
    return;
  }

  let result = await factoryRequest(
    "/api/factory/run",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic }),
    },
    null
  );

  if (!result) {
    result = await factoryRequest(
      "/api/task",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          type: "automation",
          title: `factory_topic:${topic}`,
          payload: { topic },
        }),
      },
      { ok: false, error: "factory_run_unavailable" }
    );
  }

  factoryWrite("factoryActionResult", result);
  await factoryRefresh();
}

(function initFactoryTab() {
  const runBtn = document.getElementById("factoryRunBtn");
  const refreshBtn = document.getElementById("factoryRefreshBtn");
  if (runBtn) runBtn.addEventListener("click", async () => factoryRunTopic());
  if (refreshBtn) refreshBtn.addEventListener("click", async () => factoryRefresh());
  factoryRefresh();
})();
