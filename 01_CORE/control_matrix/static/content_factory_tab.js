async function cfFetchJson(url, fallback) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) return fallback;
    return await response.json();
  } catch (_err) {
    return fallback;
  }
}

async function cfLogAction(action, target) {
  try {
    await fetch("/api/control-matrix/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, target }),
    });
  } catch (_err) {
    // ignore logging failures on UI
  }
}

function cfRender(id, payload) {
  const node = document.getElementById(id);
  if (!node) return;
  node.textContent = JSON.stringify(payload, null, 2);
}

async function cfRefresh() {
  const [kpi, last] = await Promise.all([
    cfFetchJson("/api/factory/kpi", {}),
    cfFetchJson("/api/factory/last", {}),
  ]);
  cfRender("cfKpi", kpi);
  cfRender("cfLastRun", last);
}

async function cfRunFactory() {
  const input = document.getElementById("cfTopicInput");
  const status = document.getElementById("cfRunStatus");
  const topic = (input && input.value ? input.value : "").trim();
  if (!topic) {
    status.textContent = "topic_required";
    return;
  }
  status.textContent = "running...";
  await cfLogAction("factory_run_click", topic);
  try {
    const response = await fetch("/api/factory/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic }),
    });
    const payload = await response.json();
    status.textContent = JSON.stringify(payload, null, 2);
  } catch (err) {
    status.textContent = `factory_run_failed: ${err.message}`;
  }
  await cfRefresh();
}

(function initContentFactoryTab() {
  const btn = document.getElementById("cfRunBtn");
  if (btn) {
    btn.addEventListener("click", cfRunFactory);
  }
  cfRefresh();
  setInterval(cfRefresh, 10000);
})();
