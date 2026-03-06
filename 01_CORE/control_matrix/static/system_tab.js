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

function sysSetHtml(id, html) {
  const node = document.getElementById(id);
  if (!node) return;
  node.innerHTML = html;
}

function sysBadgeState(value, fallbackWarn = false) {
  if (typeof value !== "number") {
    return fallbackWarn ? "warn" : "ok";
  }
  if (value > 0) return "warn";
  return "ok";
}

function sysBuildBadge(label, value, state) {
  return `<span class="cp-badge ${state}">${label}: ${value}</span>`;
}

function sysSetExpandedState(expanded) {
  const toggle = document.getElementById("sysControlPlaneToggle");
  const detail = document.getElementById("sysControlPlane");
  if (!toggle || !detail) return;
  toggle.setAttribute("aria-expanded", expanded ? "true" : "false");
  toggle.textContent = expanded ? "Hide Raw Detail" : "Show Raw Detail";
  detail.classList.toggle("cp-detail-hidden", !expanded);
}

async function sysRefreshMetrics() {
  const status = await sysFetchJson("/api/system/status", { error: "status_unavailable" });
  sysWrite("sysMetrics", status);
}

async function sysRefreshControlPlane() {
  const observability = await sysFetchJson("/api/system/observability", { error: "observability_unavailable" });
  const commandBus = observability && typeof observability === "object" ? observability.command_bus : null;
  const agentKernel = observability && typeof observability === "object" ? observability.agent_kernel : null;
  const payload = {
    generated_at_utc: observability.generated_at_utc || null,
    sync_status: observability.sync_status || "unknown",
    observed_system_status: observability.observed_system_status || "unknown",
    module_summary: observability.module_summary || {},
    queue: commandBus && typeof commandBus === "object" ? commandBus.queue || {} : {},
    verification: commandBus && typeof commandBus === "object" ? commandBus.verification || {} : {},
    hygiene: commandBus && typeof commandBus === "object" ? commandBus.hygiene || {} : {},
    agent_kernel: agentKernel && typeof agentKernel === "object" ? agentKernel : {},
  };
  const verification = payload.verification || {};
  const queue = payload.queue || {};
  const hygiene = payload.hygiene || {};
  const kernel = payload.agent_kernel || {};
  const moduleSummary = payload.module_summary || {};
  const badgeHtml = [
    sysBuildBadge("System", payload.observed_system_status || "unknown", payload.observed_system_status === "ok" ? "ok" : "warn"),
    sysBuildBadge("Queue", queue.queue_depth ?? "n/a", Number(queue.queue_depth || 0) > 0 ? "warn" : "ok"),
    sysBuildBadge("Verified", verification.verified ?? 0, "ok"),
    sysBuildBadge("Blocked", verification.blocked ?? 0, sysBadgeState(verification.blocked)),
    sysBuildBadge("Approval", verification.approval_required ?? 0, sysBadgeState(verification.approval_required)),
    sysBuildBadge("Legacy", hygiene.legacy_entry_count ?? 0, sysBadgeState(hygiene.legacy_entry_count)),
    sysBuildBadge("Kernel GW", kernel.gateway_reachable ? "up" : "down", kernel.gateway_reachable ? "ok" : "warn"),
  ].join("");
  const metaHtml = [
    `<div><strong>Latest verification:</strong> ${verification.latest_verification_status || "unknown"}</div>`,
    `<div><strong>Last queue event:</strong> ${queue.last_event || "unknown"}</div>`,
    `<div><strong>Modules:</strong> pass ${moduleSummary.pass ?? 0}, skipped ${moduleSummary.skipped ?? 0}, unknown ${moduleSummary.unknown ?? 0}</div>`,
    `<div><strong>Normalization applied:</strong> ${hygiene.normalization_applied ? "yes" : "no"}</div>`,
    `<div><strong>Agent kernel local tools:</strong> ${Array.isArray(kernel.local_tools) && kernel.local_tools.length ? kernel.local_tools.join(", ") : "none"}</div>`,
  ].join("");
  sysSetHtml("sysControlPlaneBadges", badgeHtml);
  sysSetHtml("sysControlPlaneMeta", metaHtml);
  sysWrite("sysControlPlane", payload);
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
  await Promise.all([sysRefreshMetrics(), sysRefreshControlPlane(), sysRefreshLogPanel()]);
}

(function initSystemTab() {
  const btn = document.getElementById("sysLogRefreshBtn");
  const controlPlaneToggle = document.getElementById("sysControlPlaneToggle");
  if (btn) {
    btn.addEventListener("click", async () => {
      await sysRefreshLogPanel();
    });
  }
  if (controlPlaneToggle) {
    sysSetExpandedState(false);
    controlPlaneToggle.addEventListener("click", () => {
      const expanded = controlPlaneToggle.getAttribute("aria-expanded") === "true";
      sysSetExpandedState(!expanded);
    });
  }
  sysRefreshAll();
  setInterval(() => {
    sysRefreshMetrics();
    sysRefreshControlPlane();
  }, 5000);
})();
