async function fetchJson(url, fallback) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) {
      return fallback;
    }
    return await response.json();
  } catch (_err) {
    return fallback;
  }
}

function write(id, payload) {
  const node = document.getElementById(id);
  node.textContent = JSON.stringify(payload, null, 2);
}

async function refreshDashboard() {
  const [status, agents, tickets, activity] = await Promise.all([
    fetchJson("/api/status", {}),
    fetchJson("/api/agents", {}),
    fetchJson("/api/tickets", []),
    fetchJson("/api/workflow-activity", []),
  ]);

  write("systemStatus", status);
  write("agents", agents);
  write("tickets", tickets);
  write("workflowActivity", activity);
  document.getElementById("updated").textContent = `updated ${new Date().toLocaleTimeString()}`;
}

refreshDashboard();
setInterval(refreshDashboard, 3000);
