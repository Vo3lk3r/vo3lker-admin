async function fetchGuardianJson(url, fallback) {
  try {
    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) return fallback;
    return await response.json();
  } catch (_err) {
    return fallback;
  }
}

function tabSwitchSetup() {
  const buttons = document.querySelectorAll(".tab-btn");
  const pages = document.querySelectorAll(".tab-page");
  buttons.forEach((button) => {
    button.addEventListener("click", () => {
      const tab = button.getAttribute("data-tab");
      buttons.forEach((b) => b.classList.remove("active"));
      pages.forEach((p) => p.classList.remove("active"));
      button.classList.add("active");
      const page = document.getElementById(tab);
      if (page) page.classList.add("active");
    });
  });
}

function renderGuardianViolations(items) {
  const last20 = Array.isArray(items) ? items.slice(-20).reverse() : [];
  const mapped = last20.map((row) => ({
    time: row.time || "",
    action: row.action || (row.event && row.event.action) || "",
    reason: row.reason || (row.event && row.event.reason) || "",
  }));
  document.getElementById("guardianViolations").textContent = JSON.stringify(mapped, null, 2);
}

function renderGuardianAudit(items) {
  const last20 = Array.isArray(items) ? items.slice(-20).reverse() : [];
  const mapped = last20.map((row) => ({
    time: row.time || "",
    kind: row.kind || "",
    decision: (row.event && row.event.decision) || "",
    reason: (row.event && row.event.reason) || "",
    action: (row.event && row.event.action) || "",
  }));
  document.getElementById("guardianAudit").textContent = JSON.stringify(mapped, null, 2);
}

function updateBadge(status) {
  const badge = document.getElementById("guardianStatusBadge");
  const enabled = !!status.quarantine_enabled;
  badge.textContent = enabled ? "ON" : "OFF";
  badge.classList.remove("on", "off");
  badge.classList.add(enabled ? "on" : "off");
}

async function refreshGuardianTab() {
  const [status, violations, audit] = await Promise.all([
    fetchGuardianJson("/api/guardian/status", {}),
    fetchGuardianJson("/api/guardian/violations", []),
    fetchGuardianJson("/api/guardian/audit", []),
  ]);

  updateBadge(status);
  document.getElementById("guardianStatus").textContent = JSON.stringify(
    {
      quarantine_enabled: !!status.quarantine_enabled,
      quarantine_reason: status.quarantine_reason || "",
    },
    null,
    2
  );
  document.getElementById("guardianAllowlist").textContent = JSON.stringify(status.quarantine_allowlist || [], null, 2);
  renderGuardianViolations(violations);
  renderGuardianAudit(audit);
}

async function toggleQuarantine(mode) {
  try {
    const response = await fetch("/api/guardian/quarantine-toggle", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode }),
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      throw new Error(payload.error || payload.stderr || "toggle_failed");
    }
  } catch (err) {
    alert(`Guardian toggle failed: ${err.message}`);
  }
  await refreshGuardianTab();
}

function guardianButtonSetup() {
  const onBtn = document.getElementById("quarantineOnBtn");
  const offBtn = document.getElementById("quarantineOffBtn");
  onBtn.addEventListener("click", async () => toggleQuarantine("on"));
  offBtn.addEventListener("click", async () => toggleQuarantine("off"));
}

tabSwitchSetup();
guardianButtonSetup();
refreshGuardianTab();
setInterval(refreshGuardianTab, 3000);
