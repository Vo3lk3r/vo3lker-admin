const state = {
  refreshMs: 2000,
  timelineSearch: '',
  timelineDate: 'all',
  timelineFilter: 'all',
  timelineLimit: 10,
  timelineSort: 'newest',
  timelineGroup: 'none',
  reportMode: 'content',
};

async function fetchJson(url, options = {}) {
  const resp = await fetch(url, options);
  if (!resp.ok) {
    throw new Error(`${resp.status} ${resp.statusText}`);
  }
  return resp.json();
}

function setText(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}

function getSelectedValue(id, fallback) {
  const el = document.getElementById(id);
  return el ? el.value : fallback;
}

function setChip(id, label, status) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = `${label}: ${status ?? '-'}`;
  el.className = 'chip';
  if (status === 'ok' || status === 'pass') {
    el.classList.add('chip-ok');
    return;
  }
  if (status === 'warn') {
    el.classList.add('chip-warn');
    return;
  }
  if (status === 'fail') {
    el.classList.add('chip-fail');
    return;
  }
  el.classList.add('chip-neutral');
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

async function showLatestKeyHealthReport() {
  const out = document.getElementById('system-output');
  if (!out) return;
  try {
    const report = await fetchJson('/api/key-health/latest');
    out.textContent = JSON.stringify(report, null, 2);
  } catch (e) {
    out.textContent = `Key-Health-Report Fehler: ${e.message}`;
  }
}

async function showLatestHealthcheckReport() {
  const out = document.getElementById('system-output');
  if (!out) return;
  try {
    const report = await fetchJson('/api/healthcheck/latest');
    out.textContent = report.content || JSON.stringify(report, null, 2);
  } catch (e) {
    out.textContent = `Healthcheck-Report Fehler: ${e.message}`;
  }
}

async function showLatestVerifyReport() {
  const out = document.getElementById('system-output');
  if (!out) return;
  try {
    const report = await fetchJson('/api/verify/latest');
    out.textContent = report.report_md || JSON.stringify(report.report_json || report, null, 2);
  } catch (e) {
    out.textContent = `Verify-Report Fehler: ${e.message}`;
  }
}

async function showLatestRecoveryReport() {
  const out = document.getElementById('system-output');
  if (!out) return;
  try {
    const report = await fetchJson('/api/recovery/latest');
    out.textContent = JSON.stringify(report.report_json || report, null, 2);
  } catch (e) {
    out.textContent = `Recovery-Report Fehler: ${e.message}`;
  }
}

async function showLatestManifestReport() {
  const out = document.getElementById('system-output');
  if (!out) return;
  try {
    const report = await fetchJson('/api/manifest/latest');
    out.textContent = JSON.stringify(report, null, 2);
  } catch (e) {
    out.textContent = `Manifest-Report Fehler: ${e.message}`;
  }
}

async function showLatestProbeReport() {
  const out = document.getElementById('system-output');
  if (!out) return;
  try {
    const report = await fetchJson('/api/probe/latest');
    out.textContent = JSON.stringify(report, null, 2);
  } catch (e) {
    out.textContent = `Probe-Report Fehler: ${e.message}`;
  }
}

function formatProbeSummary(report) {
  const summary = report?.summary || {};
  const fallback = report?.fallback || {};
  return JSON.stringify({
    overall_status: report?.overall_status ?? null,
    total_checks: summary.total ?? null,
    ok_checks: summary.ok ?? null,
    failed_checks: summary.failed ?? null,
    failed_paths: summary.failed_paths ?? null,
    fallback_reason: fallback.reason ?? null,
    dependency_mismatch: fallback.dependency_mismatch ?? null,
    report_path: report?.report_path ?? null,
  }, null, 2);
}

function sortHistoryEntries(entries) {
  const rows = [...entries];
  if (state.timelineSort === 'oldest') {
    rows.sort((a, b) => String(a.updated_at_utc || '').localeCompare(String(b.updated_at_utc || '')));
    return rows;
  }
  if (state.timelineSort === 'status') {
    const weight = { fail: 0, warn: 1, ok: 2, pass: 2, unknown: 3 };
    rows.sort((a, b) => {
      const left = weight[String(a.status || 'unknown').toLowerCase()] ?? 9;
      const right = weight[String(b.status || 'unknown').toLowerCase()] ?? 9;
      if (left !== right) return left - right;
      return String(b.updated_at_utc || '').localeCompare(String(a.updated_at_utc || ''));
    });
    return rows;
  }
  rows.sort((a, b) => String(b.updated_at_utc || '').localeCompare(String(a.updated_at_utc || '')));
  return rows;
}

function matchesDateFilter(entry) {
  if (state.timelineDate === 'all') return true;
  const raw = String(entry.updated_at_utc || '');
  if (!raw) return false;
  const ts = new Date(raw);
  if (Number.isNaN(ts.getTime())) return false;
  const now = new Date();
  if (state.timelineDate === 'today') {
    return ts.toDateString() === now.toDateString();
  }
  if (state.timelineDate === '24h') {
    return (now.getTime() - ts.getTime()) <= 24 * 60 * 60 * 1000;
  }
  if (state.timelineDate === '7d') {
    return (now.getTime() - ts.getTime()) <= 7 * 24 * 60 * 60 * 1000;
  }
  return true;
}

function renderHistoryCards(entries) {
  return entries.map((entry) => `
    <article class="timeline-card status-${escapeHtml(entry.status || 'neutral')}">
      <div class="timeline-head">
        <span class="chip chip-${entry.status === 'ok' || entry.status === 'pass' ? 'ok' : entry.status === 'warn' ? 'warn' : entry.status === 'fail' ? 'fail' : 'neutral'}">${escapeHtml(entry.status || '-')}</span>
        <span class="timeline-time">${escapeHtml(entry.updated_at_utc || '-')}</span>
      </div>
      <div class="timeline-run">${escapeHtml(entry.run_id || '-')}</div>
      <div class="timeline-metrics">
        <span class="timeline-pill">modules ${escapeHtml(entry.system_map_modules ?? '-')}</span>
        <span class="timeline-pill">deps ${escapeHtml(entry.system_map_dependencies ?? '-')}</span>
        <span class="timeline-pill">registry ${escapeHtml(entry.registry_total_agents ?? '-')}</span>
        <span class="timeline-pill">state ${escapeHtml(entry.state_overall_status ?? '-')}</span>
        <span class="timeline-pill">component ${escapeHtml(entry.control_center_component ?? '-')}</span>
      </div>
    </article>
  `).join('');
}

function renderHistoryEntries(data) {
  const sourceEntries = Array.isArray(data.entries) ? data.entries : [];
  const sortedEntries = sortHistoryEntries(sourceEntries);
  const filteredEntries = sortedEntries.filter((entry) => {
    const haystack = `${entry.run_id || ''} ${entry.updated_at_utc || ''} ${entry.status || ''} ${entry.control_center_component || ''}`.toLowerCase();
    const matchesSearch = !state.timelineSearch || haystack.includes(state.timelineSearch);
    const matchesStatus = state.timelineFilter === 'all' || String(entry.status || '').toLowerCase() === state.timelineFilter;
    const matchesDate = matchesDateFilter(entry);
    return matchesSearch && matchesStatus && matchesDate;
  });
  const entries = filteredEntries.slice(0, state.timelineLimit);
  if (!entries.length) {
    return 'Keine Laufhistorie gefunden.';
  }
  const header = `
    <div class="timeline-card status-${escapeHtml(Object.keys(data.status_counts || {})[0] || 'neutral')}">
      <div class="timeline-head">
        <span class="timeline-pill">count ${escapeHtml(entries.length)}</span>
        <span class="timeline-pill">latest ${escapeHtml(data.latest_updated_at_utc || '-')}</span>
        <span class="timeline-pill">search ${escapeHtml(state.timelineSearch || '-')}</span>
        <span class="timeline-pill">date ${escapeHtml(state.timelineDate)}</span>
        <span class="timeline-pill">filter ${escapeHtml(state.timelineFilter)}</span>
        <span class="timeline-pill">limit ${escapeHtml(state.timelineLimit)}</span>
        <span class="timeline-pill">sort ${escapeHtml(state.timelineSort)}</span>
        <span class="timeline-pill">group ${escapeHtml(state.timelineGroup)}</span>
        <span class="timeline-pill">status ${escapeHtml(JSON.stringify(data.status_counts || {}))}</span>
      </div>
      <div class="timeline-run">${escapeHtml(data.history_path || '-')}</div>
    </div>
  `;
  if (state.timelineGroup !== 'status') {
    return `${header}${renderHistoryCards(entries)}`;
  }
  const grouped = new Map();
  entries.forEach((entry) => {
    const key = String(entry.status || 'unknown').toLowerCase();
    if (!grouped.has(key)) grouped.set(key, []);
    grouped.get(key).push(entry);
  });
  const sections = [...grouped.entries()].map(([status, rows]) => `
    <section class="timeline-group">
      <h4 class="timeline-group-title">${escapeHtml(status.toUpperCase())}</h4>
      ${renderHistoryCards(rows)}
    </section>
  `).join('');
  return `${header}${sections}`;
}

function renderProbeDetails(report) {
  const summary = report?.summary || {};
  const fallback = report?.fallback || {};
  const checks = Array.isArray(report?.checks) ? report.checks : [];
  const head = `
    <div class="probe-head">
      <span class="chip chip-${report?.overall_status === 'ok' ? 'ok' : report?.overall_status === 'warn' ? 'warn' : 'fail'}">${escapeHtml(report?.overall_status ?? '-')}</span>
      <span class="timeline-pill">total ${escapeHtml(summary.total ?? '-')}</span>
      <span class="timeline-pill">ok ${escapeHtml(summary.ok ?? '-')}</span>
      <span class="timeline-pill">failed ${escapeHtml(summary.failed ?? '-')}</span>
      <span class="timeline-pill">reason ${escapeHtml(fallback.reason ?? '-')}</span>
    </div>
    <div class="timeline-run">${escapeHtml(report?.report_path ?? '-')}</div>
  `;
  const rows = checks.map((check) => {
    const status = check.ok ? 'ok' : 'fail';
    return `
      <div class="probe-row">
        <span class="probe-path">${escapeHtml(check.path ?? '-')}</span>
        <span class="probe-status chip chip-${status === 'ok' ? 'ok' : 'fail'}">${escapeHtml(status)}</span>
        <span class="probe-code timeline-pill">${escapeHtml(check.status_code ?? '-')}</span>
      </div>
    `;
  }).join('');
  return `${head}<div class="probe-grid">${rows}</div>`;
}

function renderRuntimeStatus(runtime) {
  const status = runtime?.listener_active ? 'ok' : 'warn';
  const hint = runtime?.status_hint || '-';
  return `
    <div class="probe-head">
      <span class="chip chip-${status}">${escapeHtml(status)}</span>
      <span class="timeline-pill">pid ${escapeHtml(runtime?.pid ?? '-')}</span>
      <span class="timeline-pill">port ${escapeHtml(runtime?.port ?? '-')}</span>
      <span class="timeline-pill">listener ${escapeHtml(runtime?.listener_active ?? false)}</span>
      <span class="timeline-pill">listener_pid ${escapeHtml(runtime?.listener_pid ?? '-')}</span>
      <span class="timeline-pill">match ${escapeHtml(runtime?.pid_matches_listener ?? '-')}</span>
      <span class="timeline-pill">diagnose ${escapeHtml(runtime?.diagnose_status ?? '-')}</span>
      <span class="timeline-pill">hint ${escapeHtml(hint)}</span>
    </div>
    <div class="timeline-run">${escapeHtml(runtime?.last_diagnose_report ?? '-')}</div>
  `;
}

function activateTab(tab) {
  document.querySelectorAll('.tab').forEach((b) => b.classList.toggle('active', b.dataset.tab === tab));
  document.querySelectorAll('main .panel').forEach((p) => p.classList.toggle('active', p.id === `tab-${tab}`));
}

async function loadStatus() {
  try {
    const s = await fetchJson('/api/status');
    setText('meta', `${s.hostname} | ${s.time} | Port ${s.port}`);
    setText('cpu', `${s.cpu_percent}%`);
    setText('ram', `${s.ram_percent}%`);
    setText('disk', `${s.disk_percent}%`);
    setText('queue-size', `${s.queue_size}`);
  } catch (e) {
    setText('meta', `Statusfehler: ${e.message}`);
  }
}

async function loadQueue() {
  const body = document.getElementById('queue-body');
  try {
    const rows = await fetchJson('/api/queue');
    body.innerHTML = '';
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="5">Keine Daten.</td></tr>';
      return;
    }
    rows.forEach((row) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `<td>${row.id ?? '-'}</td><td>${row.type ?? '-'}</td><td>${row.status ?? '-'}</td><td>${row.created_at ?? '-'}</td><td>${row.result ?? '-'}</td>`;
      body.appendChild(tr);
    });
  } catch (e) {
    body.innerHTML = `<tr><td colspan="5">Fehler: ${e.message}</td></tr>`;
  }
}

async function loadRunners() {
  const body = document.getElementById('runners-body');
  try {
    const rows = await fetchJson('/api/runners');
    body.innerHTML = '';
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="4">Keine Daten.</td></tr>';
      return;
    }
    rows.forEach((row) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `<td>${row.id ?? '-'}</td><td>${row.state ?? '-'}</td><td>${row.last_update ?? '-'}</td><td>${row.last_result ?? '-'}</td>`;
      body.appendChild(tr);
    });
  } catch (e) {
    body.innerHTML = `<tr><td colspan="4">Fehler: ${e.message}</td></tr>`;
  }
}

async function loadTrust() {
  const out = document.getElementById('trust-output');
  try {
    const t = await fetchJson('/api/trust');
    out.textContent = JSON.stringify(t, null, 2);
  } catch (e) {
    out.textContent = `Fehler: ${e.message}`;
  }
}

async function loadAgents() {
  const out = document.getElementById('agents-output');
  try {
    const a = await fetchJson('/api/agents');
    out.textContent = JSON.stringify(a, null, 2);
  } catch (e) {
    out.textContent = `Fehler: ${e.message}`;
  }
}

async function loadControlCenter() {
  const out = document.getElementById('control-center-output');
  const reportOut = document.getElementById('report-center-output');
  const probeDetailOut = document.getElementById('probe-detail-output');
  const runtimeOut = document.getElementById('runtime-status-output');
  if (!out) return;
  try {
    const data = await fetchJson('/api/control-center');
    const manifest = data.manifest || {};
    const latest = data.latest || {};
    const recovery = data.recovery || {};
    const verify = data.verify || {};
    const probe = data.probe || {};
    const runtime = data.runtime || {};
    const diagnose = data.diagnose || {};
    const healthSummary = data.health_summary || {};
    const keyHealth = data.key_health || {};
    const probeStatus = probe.overall_status || recovery.steps?.find?.((step) => step.id === 'dashboard_probe')?.status || null;
    const keyHealthStatus = keyHealth.ok === true ? 'ok' : (Object.keys(keyHealth).length ? 'warn' : 'fail');
    const healthcheckStatus = recovery.steps?.find?.((step) => step.id === 'healthcheck')?.status || 'n/a';
    setChip('chip-manifest', 'Manifest', latest.overall_status || null);
    setChip('chip-recovery', 'Recovery', recovery.overall_status || verify.overall_status || null);
    setChip('chip-verify', 'Verify', verify.overall_status || null);
    setChip('chip-probe', 'Probe', probeStatus);
    setChip('chip-healthcheck', 'Healthcheck', healthcheckStatus);
    setChip('chip-key-health', 'Keys', keyHealthStatus);
    out.textContent = JSON.stringify({
      component: manifest.component || null,
      host: manifest.primary_server?.host || null,
      port: manifest.primary_server?.port || null,
      api_modules: (manifest.api_modules || []).length,
      runtime_ops: (manifest.runtime_ops || []).length,
      latest_status: latest.overall_status || null,
      latest_checked_at: latest.updated_at_utc || null,
      recovery_status: recovery.overall_status || null,
      verify_status: verify.overall_status || null,
      probe_status: probeStatus,
      probe_reason: probe.fallback?.reason || null,
      probe_dependency_mismatch: probe.fallback?.dependency_mismatch || null,
      probe_failed_paths: probe.summary?.failed_paths || null,
      runtime_pid: runtime.pid ?? null,
      runtime_port: runtime.port ?? null,
      runtime_listener_active: runtime.listener_active ?? null,
      runtime_diagnose_status: diagnose.overall_status ?? runtime.diagnose_status ?? null,
      runtime_last_startup: runtime.last_startup_event ?? null,
      runtime_last_diagnose: runtime.last_diagnose_at_utc ?? null,
      health_summary: healthSummary,
      key_health_ok: keyHealth.ok ?? null,
      key_health_github: keyHealth.status?.github ?? null,
      key_health_openai: keyHealth.status?.openai ?? null,
      key_health_telegram: keyHealth.status?.telegram ?? null,
      key_health_ts: keyHealth.ts ?? null,
      key_health_report_path: keyHealth.report_path ?? null,
    }, null, 2);
    if (probeDetailOut) {
      probeDetailOut.innerHTML = renderProbeDetails(probe);
    }
    if (runtimeOut) {
      runtimeOut.innerHTML = renderRuntimeStatus(runtime);
    }
    const runtimeMeta = document.getElementById('runtime-status-meta');
    if (runtimeMeta) {
      runtimeMeta.textContent = `Runtime: startup=${runtime.last_startup_event || '-'} | diagnose=${runtime.last_diagnose_at_utc || '-'} | keys=${keyHealth.mode || 'latest_report'} | summary=${healthSummary.overall_status || '-'}`;
    }
    if (reportOut) {
      reportOut.textContent = JSON.stringify({
        manifest_latest_path: 'via /api/manifest/latest',
        probe_latest_path: probe.report_path ?? 'via /api/probe/latest',
        diagnose_latest_path: runtime.last_diagnose_report ?? null,
        probe_reason: probe.fallback?.reason ?? null,
        verify_report_md: verify.report_md || verify.report_md_path || null,
        verify_report_json: verify.report_json || verify.report_json_path || null,
        recovery_report_json: data.recovery?.report_json_path || 'C:\\Users\\volke\\Vo3lk3r\\01_CORE\\dev_agent\\data\\recovery_report.json',
        healthcheck_report: 'via /api/healthcheck/latest',
        key_health_report: keyHealth.report_path ?? null,
        key_health_mode: keyHealth.mode ?? null,
        key_health_reason: keyHealth.reason ?? null,
        health_summary: healthSummary,
      }, null, 2);
    }
  } catch (e) {
    out.textContent = `Fehler: ${e.message}`;
    setChip('chip-manifest', 'Manifest', 'n/a');
    setChip('chip-recovery', 'Recovery', 'n/a');
    setChip('chip-verify', 'Verify', 'fail');
    setChip('chip-probe', 'Probe', 'n/a');
    setChip('chip-healthcheck', 'Healthcheck', 'fail');
    setChip('chip-key-health', 'Keys', 'fail');
    if (probeDetailOut) {
      probeDetailOut.textContent = `Probe-Details Fehler: ${e.message}`;
    }
    if (runtimeOut) {
      runtimeOut.textContent = `Runtime-Status Fehler: ${e.message}`;
    }
    const runtimeMeta = document.getElementById('runtime-status-meta');
    if (runtimeMeta) {
      runtimeMeta.textContent = `Runtime: Fehler`;
    }
    if (reportOut) {
      reportOut.textContent = `Report-Center Fehler: ${e.message}`;
    }
  }
}

async function loadTimeline() {
  const out = document.getElementById('timeline-output');
  if (!out) return;
  try {
    state.timelineSearch = String(getSelectedValue('timeline-search', state.timelineSearch)).trim().toLowerCase();
    state.timelineDate = getSelectedValue('timeline-date', state.timelineDate);
    state.timelineFilter = getSelectedValue('timeline-filter', state.timelineFilter);
    state.timelineLimit = parseInt(getSelectedValue('timeline-limit', String(state.timelineLimit)), 10) || 10;
    state.timelineSort = getSelectedValue('timeline-sort', state.timelineSort);
    state.timelineGroup = getSelectedValue('timeline-group', state.timelineGroup);
    const data = await fetchJson(`/api/dev-agent/history?limit=${state.timelineLimit}`);
    out.innerHTML = renderHistoryEntries(data);
  } catch (e) {
    out.textContent = `History-Fehler: ${e.message}`;
  }
}

async function loadReportCenter(reportType = 'all') {
  const out = document.getElementById('report-center-output');
  const meta = document.getElementById('report-center-meta');
  const statusBlock = document.getElementById('report-status-block');
  if (!out) return;
  try {
    state.reportMode = getSelectedValue('report-mode', state.reportMode);
    const loaders = {
      manifest: () => fetchJson('/api/manifest/latest'),
      probe: () => fetchJson('/api/probe/latest'),
      verify: () => fetchJson('/api/verify/latest'),
      recovery: () => fetchJson('/api/recovery/latest'),
      healthcheck: () => fetchJson('/api/healthcheck/latest'),
      keys: () => fetchJson('/api/key-health/latest'),
    };
    const renderReport = (type, data) => {
      if (state.reportMode === 'paths') {
        switch (type) {
          case 'manifest':
            return JSON.stringify({ manifest_path: data.manifest_path, latest_path: data.latest_path }, null, 2);
          case 'probe':
            return JSON.stringify({ report_path: data.report_path, fallback_reason: data.fallback?.reason ?? null }, null, 2);
          case 'verify':
            return JSON.stringify({ report_json_path: data.report_json_path, report_md_path: data.report_md_path }, null, 2);
          case 'recovery':
            return JSON.stringify({ report_json_path: data.report_json_path }, null, 2);
          case 'healthcheck':
            return JSON.stringify({ report_path: data.report_path }, null, 2);
          case 'keys':
            return JSON.stringify({ report_path: data.report_path }, null, 2);
        }
      }
      if (type === 'probe') return formatProbeSummary(data);
      if (type === 'healthcheck') return data.content || JSON.stringify(data, null, 2);
      if (type === 'verify') return data.report_md || JSON.stringify(data, null, 2);
      return JSON.stringify(data, null, 2);
    };
    if (reportType !== 'all') {
      const data = await loaders[reportType]();
      out.textContent = renderReport(reportType, data);
      if (meta) meta.textContent = `Last Refresh: ${new Date().toISOString()} | ${reportType} | ${state.reportMode}`;
      return;
    }
    const [manifest, probe, verify, recovery, healthcheck, keys] = await Promise.all([
      loaders.manifest(),
      loaders.probe(),
      loaders.verify(),
      loaders.recovery(),
      loaders.healthcheck(),
      loaders.keys(),
    ]);
    if (statusBlock) {
      statusBlock.innerHTML = `
        <span class="chip chip-${manifest.latest?.overall_status === 'ok' ? 'ok' : 'warn'}">Manifest ${escapeHtml(manifest.latest?.overall_status ?? 'n/a')}</span>
        <span class="chip chip-${probe.overall_status === 'ok' ? 'ok' : probe.overall_status === 'warn' ? 'warn' : 'fail'}">Probe ${escapeHtml(probe.overall_status ?? 'n/a')}</span>
        <span class="chip chip-${verify.latest?.overall_status === 'pass' ? 'ok' : 'warn'}">Verify ${escapeHtml(verify.latest?.overall_status ?? 'n/a')}</span>
        <span class="chip chip-${recovery.latest?.overall_status === 'ok' ? 'ok' : 'warn'}">Recovery ${escapeHtml(recovery.latest?.overall_status ?? 'n/a')}</span>
        <span class="chip chip-${healthcheck.report_path ? 'ok' : 'warn'}">Healthcheck ${escapeHtml(healthcheck.report_path ? 'ready' : 'n/a')}</span>
        <span class="chip chip-${keys.ok === true ? 'ok' : 'warn'}">Keys ${escapeHtml(keys.ok === true ? 'ok' : 'warn')}</span>
      `;
    }
    out.textContent = JSON.stringify({
      manifest_path: manifest.manifest_path || null,
      manifest_latest_path: manifest.latest_path || null,
      probe_report_path: probe.report_path || null,
      probe_reason: probe.fallback?.reason || null,
      verify_report_md_path: verify.report_md_path || null,
      recovery_report_json_path: recovery.report_json_path || null,
      healthcheck_report_path: healthcheck.report_path || null,
      key_health_report_path: keys.report_path || null,
    }, null, 2);
    if (meta) meta.textContent = `Last Refresh: ${new Date().toISOString()} | all | ${state.reportMode}`;
  } catch (e) {
    out.textContent = `Report-Center Fehler: ${e.message}`;
    if (meta) meta.textContent = `Last Refresh: Fehler`;
    if (statusBlock) statusBlock.textContent = `Statusblock Fehler: ${e.message}`;
  }
}

async function showReportPaths() {
  await loadReportCenter('all');
}

async function loadPatches() {
  const out = document.getElementById('patches-output');
  try {
    const p = await fetchJson('/api/patches');
    out.textContent = JSON.stringify(p, null, 2);
  } catch (e) {
    out.textContent = `Fehler: ${e.message}`;
  }
}

async function createTask() {
  const type = document.getElementById('task-type').value;
  const title = document.getElementById('task-title').value || 'Neue Aufgabe';
  try {
    const result = await fetchJson('/api/task', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type, title, payload: {} }),
    });
    document.getElementById('system-output').textContent = JSON.stringify(result, null, 2);
    await loadQueue();
  } catch (e) {
    document.getElementById('system-output').textContent = `Taskfehler: ${e.message}`;
  }
}

async function runAction(actionId) {
  try {
    const result = await fetchJson('/api/action', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: actionId, args: {}, approval_token: '' }),
    });
    document.getElementById('system-output').textContent = JSON.stringify(result, null, 2);
    await Promise.all([loadStatus(), loadQueue(), loadRunners(), loadTrust(), loadControlCenter(), loadReportCenter()]);
  } catch (e) {
    document.getElementById('system-output').textContent = `Actionfehler: ${e.message}`;
  }
}

function wireUi() {
  document.querySelectorAll('.tab').forEach((btn) => btn.addEventListener('click', () => activateTab(btn.dataset.tab)));
  document.getElementById('refresh-system').addEventListener('click', loadStatus);
  document.getElementById('refresh-queue').addEventListener('click', loadQueue);
  document.getElementById('refresh-runners').addEventListener('click', loadRunners);
  document.getElementById('refresh-patches').addEventListener('click', loadPatches);
  document.getElementById('refresh-trust').addEventListener('click', loadTrust);
  document.getElementById('refresh-agents').addEventListener('click', loadAgents);
  document.getElementById('report-manifest').addEventListener('click', () => loadReportCenter('manifest'));
  document.getElementById('report-probe').addEventListener('click', () => loadReportCenter('probe'));
  document.getElementById('report-verify').addEventListener('click', () => loadReportCenter('verify'));
  document.getElementById('report-recovery').addEventListener('click', () => loadReportCenter('recovery'));
  document.getElementById('report-healthcheck').addEventListener('click', () => loadReportCenter('healthcheck'));
  document.getElementById('report-keys').addEventListener('click', () => loadReportCenter('keys'));
  document.getElementById('report-paths').addEventListener('click', showReportPaths);
  document.getElementById('report-refresh').addEventListener('click', () => loadReportCenter('all'));
  document.getElementById('report-mode').addEventListener('change', () => loadReportCenter('all'));
  document.getElementById('timeline-search').addEventListener('input', loadTimeline);
  document.getElementById('timeline-date').addEventListener('change', loadTimeline);
  document.getElementById('timeline-filter').addEventListener('change', loadTimeline);
  document.getElementById('timeline-limit').addEventListener('change', loadTimeline);
  document.getElementById('timeline-sort').addEventListener('change', loadTimeline);
  document.getElementById('timeline-group').addEventListener('change', loadTimeline);
  document.getElementById('create-task').addEventListener('click', createTask);
  document.getElementById('action-queue-worker').addEventListener('click', () => runAction('queue_worker_once'));
  document.getElementById('action-healthcheck').addEventListener('click', () => runAction('healthcheck'));
  document.getElementById('action-manifest').addEventListener('click', () => runAction('control_center_manifest'));
  document.getElementById('action-recovery').addEventListener('click', () => runAction('dev_agent_recover'));
  document.getElementById('action-probe').addEventListener('click', () => runAction('control_center_probe'));
  document.getElementById('action-diagnose').addEventListener('click', () => runAction('control_center_diagnose'));
  document.getElementById('action-stabilize').addEventListener('click', () => runAction('control_center_stabilize'));
  document.getElementById('action-key-health').addEventListener('click', () => runAction('key_health'));
  document.getElementById('chip-manifest').addEventListener('click', showLatestManifestReport);
  document.getElementById('chip-recovery').addEventListener('click', showLatestRecoveryReport);
  document.getElementById('chip-verify').addEventListener('click', showLatestVerifyReport);
  document.getElementById('chip-probe').addEventListener('click', showLatestProbeReport);
  document.getElementById('chip-healthcheck').addEventListener('click', showLatestHealthcheckReport);
  document.getElementById('chip-key-health').addEventListener('click', showLatestKeyHealthReport);
}

async function init() {
  wireUi();
  await Promise.all([loadStatus(), loadQueue(), loadRunners(), loadPatches(), loadTrust(), loadAgents(), loadControlCenter(), loadTimeline(), loadReportCenter()]);
  setInterval(loadStatus, state.refreshMs);
  setInterval(loadControlCenter, state.refreshMs * 2);
  setInterval(loadTimeline, state.refreshMs * 4);
}

init();
