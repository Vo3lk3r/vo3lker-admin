async function fetchPipelineKpiJson(url, fallback) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) return fallback;
    return await response.json();
  } catch (_err) {
    return fallback;
  }
}

function renderPipelineKpi(payload) {
  const node = document.getElementById("pipelineKpiState");
  if (!node) return;
  node.textContent = JSON.stringify(payload, null, 2);
}

async function refreshPipelineKpi() {
  const payload = await fetchPipelineKpiJson("/api/pipeline/kpi", {
    generated_at: "",
    runs_last_24h: 0,
    runs_last_7d: 0,
    success_rate: 0.0,
    avg_duration_seconds: 0.0,
    errors_last_24h: 0,
    last_run_time: "",
    outputs_created_last_24h: 0,
  });
  renderPipelineKpi(payload);
}

refreshPipelineKpi();
setInterval(refreshPipelineKpi, 10000);
