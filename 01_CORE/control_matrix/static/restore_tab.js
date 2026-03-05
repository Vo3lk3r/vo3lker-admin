let rstSelectedBackup = "";

async function fetchRestoreJson(url, fallback, options) {
  try {
    const response = await fetch(url, options || { cache: "no-store" });
    let data = fallback;
    try {
      data = await response.json();
    } catch (_err) {
      // keep fallback
    }
    if (!response.ok) {
      return { ok: false, ...data };
    }
    return data;
  } catch (_err) {
    return fallback;
  }
}

async function logRestoreUiAction(action, target) {
  try {
    await fetch("/api/control-matrix/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, target }),
    });
  } catch (_err) {
    // do not block UI
  }
}

function setRestoreStatus(payload) {
  const node = document.getElementById("rstStatus");
  if (!node) return;
  node.textContent = typeof payload === "string" ? payload : JSON.stringify(payload, null, 2);
}

function renderBackupList(backups) {
  const node = document.getElementById("rstBackupList");
  if (!node) return;
  node.innerHTML = "";
  const rows = Array.isArray(backups) ? backups : [];
  if (rows.length === 0) {
    node.innerHTML = "<div class='rst-item'>no backups found</div>";
    rstSelectedBackup = "";
    return;
  }
  rows.forEach((row, index) => {
    const button = document.createElement("button");
    button.className = "rst-item";
    const name = String(row.name || "");
    const size = Number(row.size || 0);
    const modified = String(row.last_modified || "");
    button.textContent = `${name} (${size} B, ${modified})`;
    button.addEventListener("click", async () => {
      rstSelectedBackup = name;
      document.querySelectorAll(".rst-item").forEach((x) => x.classList.remove("selected"));
      button.classList.add("selected");
      setRestoreStatus({ selected_backup: name });
      await logRestoreUiAction("restore_select_backup", name);
    });
    if (index === 0 && !rstSelectedBackup) {
      rstSelectedBackup = name;
      button.classList.add("selected");
    }
    node.appendChild(button);
  });
}

function renderLastRestore(payload) {
  const node = document.getElementById("rstLastResult");
  if (!node) return;
  node.textContent = JSON.stringify(payload || {}, null, 2);
}

async function refreshRestoreTab() {
  const payload = await fetchRestoreJson("/api/backup/list", { backups: [], last_restore: null });
  renderBackupList(payload.backups || []);
  renderLastRestore(payload.last_restore || {});
}

async function runRestore() {
  if (!rstSelectedBackup) {
    setRestoreStatus({ ok: false, error: "no_backup_selected" });
    return;
  }
  const token = prompt("Type confirmation token to continue:\nI_UNDERSTAND_RESTORE_OVERWRITES", "");
  if (token === null) {
    setRestoreStatus("restore canceled");
    return;
  }
  await logRestoreUiAction("restore_start_click", rstSelectedBackup);
  const payload = await fetchRestoreJson(
    "/api/backup/restore",
    { ok: false, error: "network_error" },
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ backup_name: rstSelectedBackup, confirm_token: token }),
    }
  );
  setRestoreStatus(payload);
  if (payload && Object.prototype.hasOwnProperty.call(payload, "ok")) {
    renderLastRestore(payload);
  }
  await refreshRestoreTab();
}

function setupRestoreTab() {
  const refreshBtn = document.getElementById("rstRefreshBtn");
  const restoreBtn = document.getElementById("rstRestoreBtn");
  if (!refreshBtn || !restoreBtn) return;
  refreshBtn.addEventListener("click", async () => {
    await logRestoreUiAction("restore_refresh_click", "backup_list");
    await refreshRestoreTab();
  });
  restoreBtn.addEventListener("click", async () => {
    await runRestore();
  });
}

setupRestoreTab();
refreshRestoreTab();
