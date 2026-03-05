async function sysFetchJson(url, fallback) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) return fallback;
    return await response.json();
  } catch (_err) {
    return fallback;
  }
}

function sysWrite(id, payload) {
  const node = document.getElementById(id);
  if (!node) return;
  node.textContent = typeof payload === "string" ? payload : JSON.stringify(payload, null, 2);
}

async function sysRefreshMetrics() {
  const status = await sysFetchJson("/api/status", { error: "status_unavailable" });
  sysWrite("sysMetrics", status);
}

async function sysRefreshLogPanel() {
  const logNameNode = document.getElementById("sysLogName");
  const linesNode = document.getElementById("sysLogLines");
  const name = logNameNode ? String(logNameNode.value || "server") : "server";
  const lines = linesNode ? Number(linesNode.value || 150) : 150;

  const payload = await sysFetchJson(`/api/logs?name=${encodeURIComponent(name)}&lines=${encodeURIComponent(lines)}`, null);
  if (!payload) {
    sysWrite("sysLogPanel", { ok: false, error: "log_endpoint_unavailable", name, lines });
    return;
  }
  sysWrite("sysLogPanel", payload);
}

async function sysRefreshAll() {
  await Promise.all([sysRefreshMetrics(), sysRefreshLogPanel()]);
}

(function initSystemTab() {
  const btn = document.getElementById("sysLogRefreshBtn");
  if (btn) {
    btn.addEventListener("click", async () => {
      await sysRefreshLogPanel();
    });
  }
  sysRefreshAll();
  setInterval(sysRefreshMetrics, 5000);
})();
