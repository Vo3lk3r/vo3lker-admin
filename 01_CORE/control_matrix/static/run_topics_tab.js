(function () {
  "use strict";

  const TOPICS_EL = document.getElementById("rtTopics");
  const START_BTN = document.getElementById("rtStartBtn");
  const STOP_BTN = document.getElementById("rtStopBtn");
  const STATUS_EL = document.getElementById("rtStatus");
  const LOG_EL = document.getElementById("rtLogViewer");
  const RESULTS_EL = document.getElementById("rtResults");
  const RUN_ID_EL = document.getElementById("rtRunId");

  if (!TOPICS_EL || !START_BTN || !STOP_BTN || !STATUS_EL || !LOG_EL || !RESULTS_EL || !RUN_ID_EL) {
    return;
  }

  let currentRunId = "";

  async function apiGet(path) {
    const response = await fetch(path, { cache: "no-store" });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.error || data.detail || ("HTTP " + response.status));
    }
    return data;
  }

  async function apiPost(path, body) {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {})
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.error || data.detail || ("HTTP " + response.status));
    }
    return data;
  }

  async function uiLog(action, target) {
    try {
      await apiPost("/api/control-matrix/log", { action, target });
    } catch (_) {
      return;
    }
  }

  async function refreshTopics() {
    try {
      const payload = await apiGet("/api/topics/config");
      const topics = Array.isArray(payload.topics) ? payload.topics : [];
      TOPICS_EL.textContent = topics.map((t, i) => (i + 1) + ". " + t).join("\n") || "No topics configured.";
    } catch (error) {
      TOPICS_EL.textContent = "Error: " + error.message;
    }
  }

  async function refreshResults() {
    try {
      const payload = await apiGet("/api/topics/results");
      const rows = Array.isArray(payload.results) ? payload.results : [];
      if (!rows.length) {
        RESULTS_EL.textContent = "No topic runs found.";
        return;
      }
      const lines = [];
      for (const row of rows.slice(0, 20)) {
        lines.push(row.name || "");
        if (row.score_0_100 !== undefined && row.score_0_100 !== null) {
          lines.push("  score: " + String(row.score_0_100) + " | status: " + String(row.kpi_status || ""));
        }
        lines.push("  " + (row.path || ""));
      }
      RESULTS_EL.textContent = lines.join("\n");
    } catch (error) {
      RESULTS_EL.textContent = "Error: " + error.message;
    }
  }

  async function refreshStatus() {
    if (!currentRunId) {
      return;
    }
    try {
      const payload = await apiGet("/api/topics/status?run_id=" + encodeURIComponent(currentRunId));
      const topicIndex = Number(payload.topic_index || 0);
      const topicTotal = Number(payload.topic_total || 0);
      const status = String(payload.status || "unknown");
      const exitCode = payload.exit_code;
      STATUS_EL.textContent =
        "run_id: " + currentRunId + "\n" +
        "status: " + status + "\n" +
        "progress: " + topicIndex + "/" + topicTotal + "\n" +
        "exit_code: " + (exitCode === undefined || exitCode === null ? "-" : String(exitCode));
      const tail = Array.isArray(payload.last_log_lines) ? payload.last_log_lines : [];
      LOG_EL.textContent = tail.join("\n") || "No log output.";
      if (status === "completed" || status === "failed") {
        await refreshResults();
      }
    } catch (error) {
      STATUS_EL.textContent = "Error: " + error.message;
    }
  }

  async function startRun() {
    START_BTN.disabled = true;
    STATUS_EL.textContent = "Starting topic run...";
    try {
      const payload = await apiPost("/api/topics/run", {});
      currentRunId = String(payload.run_id || "").trim();
      RUN_ID_EL.textContent = currentRunId ? ("run_id: " + currentRunId) : "";
      await uiLog("run_topics_start", currentRunId);
      await refreshStatus();
      await refreshResults();
    } catch (error) {
      STATUS_EL.textContent = "Start failed: " + error.message;
    } finally {
      START_BTN.disabled = false;
    }
  }

  async function stopRun() {
    if (!currentRunId) {
      STATUS_EL.textContent = "No active run_id.";
      return;
    }
    STOP_BTN.disabled = true;
    try {
      const payload = await apiPost("/api/topics/stop", { run_id: currentRunId });
      await uiLog("run_topics_stop", currentRunId);
      STATUS_EL.textContent = "Stop requested for " + currentRunId + "\nstatus: " + String(payload.status || "unknown");
      await refreshStatus();
      await refreshResults();
    } catch (error) {
      STATUS_EL.textContent = "Stop failed: " + error.message;
    } finally {
      STOP_BTN.disabled = false;
    }
  }

  START_BTN.addEventListener("click", startRun);
  STOP_BTN.addEventListener("click", stopRun);
  refreshTopics();
  refreshResults();
  setInterval(refreshStatus, 3000);
  setInterval(refreshResults, 9000);
})();
