param(
  [string]$Root = "C:\Users\volke\Vo3lk3r"
)

$ErrorActionPreference = "Stop"

function Resolve-FullPath {
  param([Parameter(Mandatory = $true)][string]$Path)
  return [System.IO.Path]::GetFullPath($Path).TrimEnd('\\')
}

function Write-JsonFile {
  param(
    [Parameter(Mandatory = $true)]$Data,
    [Parameter(Mandatory = $true)][string]$Path
  )
  $dir = Split-Path -Parent $Path
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  ($Data | ConvertTo-Json -Depth 12) | Set-Content -LiteralPath $Path -Encoding UTF8
}

$rootFull = Resolve-FullPath -Path $Root
$allowedRoot = Resolve-FullPath -Path "C:\Users\volke\Vo3lk3r"
if ($rootFull -ne $allowedRoot) { throw "Root ausserhalb erlaubter Sandbox." }

$logDir = Join-Path $rootFull "04_OUTPUT\logs"
$dataDir = Join-Path $rootFull "01_CORE\control_center_v5\data"
$dashboardJsonPath = Join-Path $dataDir "dashboard.json"
$runsJsonPath = Join-Path $dataDir "runs_last_50.json"
$dashboardHtmlPath = Join-Path $rootFull "01_CORE\control_center_v5\dashboard.html"
$registryPath = Join-Path $rootFull "06_REGISTRY\CONTROL_CENTER_V5_INDEX.json"

New-Item -ItemType Directory -Force -Path $logDir,$dataDir,(Split-Path -Parent $registryPath) | Out-Null

$files = @(Get-ChildItem -LiteralPath $logDir -Filter *.json -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending)

$runs = New-Object System.Collections.Generic.List[object]
$actionCounter = @{}
$blockedCount = 0
$totalCount = 0

foreach ($f in $files) {
  $name = $f.BaseName
  $actionType = ($name -split '_')[0]
  if (-not $actionCounter.ContainsKey($actionType)) { $actionCounter[$actionType] = 0 }
  $actionCounter[$actionType] += 1

  $ok = $true
  $reason = ""
  $timestamp = $f.LastWriteTime.ToString("o")

  try {
    $obj = Get-Content -LiteralPath $f.FullName -Raw | ConvertFrom-Json
    if ($obj.PSObject.Properties.Name -contains "ok") {
      $ok = [bool]$obj.ok
    }
    if ($obj.PSObject.Properties.Name -contains "generated_at" -and $obj.generated_at) {
      $timestamp = [string]$obj.generated_at
    } elseif ($obj.PSObject.Properties.Name -contains "checked_at" -and $obj.checked_at) {
      $timestamp = [string]$obj.checked_at
    }

    if (-not $ok) {
      if ($obj.PSObject.Properties.Name -contains "error") { $reason = [string]$obj.error }
      elseif ($obj.PSObject.Properties.Name -contains "detail") { $reason = [string]$obj.detail }
      else { $reason = "ok=false" }
    }
  } catch {
    $ok = $false
    $reason = "json_parse_error"
  }

  if (-not $ok) { $blockedCount++ }
  $totalCount++

  $runs.Add([pscustomobject]@{
    timestamp = $timestamp
    type = $actionType
    file = $f.Name
    ok = $ok
    reason = $reason
  }) | Out-Null
}

$runsLast50 = @($runs | Select-Object -First 50)
$blockedRate = if ($totalCount -gt 0) { [math]::Round(($blockedCount / $totalCount) * 100, 2) } else { 0.0 }

$snapRoot = Join-Path $rootFull "05_BACKUP"
$snapshots = @()
if (Test-Path -LiteralPath $snapRoot) {
  $snapshots = @(Get-ChildItem -LiteralPath $snapRoot -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -like "snapshot_*" } | Sort-Object LastWriteTime -Descending)
}
$lastSnapshotTime = if ($snapshots.Count -gt 0) { $snapshots[0].LastWriteTime.ToString("o") } else { "" }

$topActions = @($actionCounter.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 10 | ForEach-Object {
  [pscustomobject]@{ action = $_.Key; count = [int]$_.Value }
})

$trustJson = @{}
$trustPath = Join-Path $rootFull "01_CORE\trust\trust.json"
if (Test-Path -LiteralPath $trustPath) {
  try { $trustJson = Get-Content -LiteralPath $trustPath -Raw | ConvertFrom-Json } catch { $trustJson = @{} }
}

$trustTrend = New-Object System.Collections.Generic.List[object]
$runHistoryPath = Join-Path $rootFull "01_CORE\memory\run_history.json"
if (Test-Path -LiteralPath $runHistoryPath) {
  try {
    $rh = Get-Content -LiteralPath $runHistoryPath -Raw | ConvertFrom-Json
    if ($rh -is [System.Collections.IEnumerable]) {
      $subset = @($rh | Select-Object -Last 20)
      $i = 0
      foreach ($row in $subset) {
        $i++
        $status = ""
        if ($row.PSObject.Properties.Name -contains "status") { $status = [string]$row.status }
        $trustTrend.Add([pscustomobject]@{
          index = $i
          status = $status
        }) | Out-Null
      }
    }
  } catch {
  }
}

$summary = [ordered]@{
  generated_at = (Get-Date -Format o)
  root = $rootFull
  logs_scanned = $totalCount
  blocked_rate_percent = $blockedRate
  snapshots = [ordered]@{
    count = $snapshots.Count
    last_snapshot_time = $lastSnapshotTime
  }
  top_actions = $topActions
  trust = [ordered]@{
    trust_score = if ($trustJson.PSObject.Properties.Name -contains 'trust_score') { [double]$trustJson.trust_score } else { 0.0 }
    successful_runs = if ($trustJson.PSObject.Properties.Name -contains 'successful_runs') { [int]$trustJson.successful_runs } else { 0 }
    failed_runs = if ($trustJson.PSObject.Properties.Name -contains 'failed_runs') { [int]$trustJson.failed_runs } else { 0 }
    policy_violations = if ($trustJson.PSObject.Properties.Name -contains 'policy_violations') { [int]$trustJson.policy_violations } else { 0 }
    last_update = if ($trustJson.PSObject.Properties.Name -contains 'last_update') { [string]$trustJson.last_update } else { "" }
  }
  trust_trend = $trustTrend
}

Write-JsonFile -Data $summary -Path $dashboardJsonPath
Write-JsonFile -Data $runsLast50 -Path $runsJsonPath

$registry = [ordered]@{
  version = "v5"
  generated_at = (Get-Date -Format o)
  root = $rootFull
  entries = @(
    [ordered]@{ name = "Startmenue"; script = "01_CORE/ops/vo3lkr.ps1"; befehl = "pwsh -NoProfile -ExecutionPolicy Bypass -File .\\01_CORE\\ops\\vo3lkr.ps1"; zweck = "Startet das deutsche Terminal-Menue" },
    [ordered]@{ name = "Governance Gate"; script = "01_CORE/ops/vo3lkr_governance_gate.ps1"; befehl = "pwsh -NoProfile -ExecutionPolicy Bypass -File .\\01_CORE\\ops\\vo3lkr_governance_gate.ps1 -Action snapshot_dryrun"; zweck = "Prueft Root/Policy/Token vor Aktionen" },
    [ordered]@{ name = "Dashboard Builder"; script = "01_CORE/control_center_v5/build_dashboard.ps1"; befehl = "pwsh -NoProfile -ExecutionPolicy Bypass -File .\\01_CORE\\control_center_v5\\build_dashboard.ps1"; zweck = "Erzeugt Dashboard-JSON und Runs-JSON" },
    [ordered]@{ name = "Dashboard HTML"; script = "01_CORE/control_center_v5/dashboard.html"; befehl = "start .\\01_CORE\\control_center_v5\\dashboard.html"; zweck = "Lokale Visualisierung fuer Logs, Backups und Trust" }
  )
}
Write-JsonFile -Data $registry -Path $registryPath

$embeddedDashboard = [System.Text.Encodings.Web.JavaScriptEncoder]::Default.Encode(($summary | ConvertTo-Json -Depth 12 -Compress))
$embeddedRuns = [System.Text.Encodings.Web.JavaScriptEncoder]::Default.Encode(($runsLast50 | ConvertTo-Json -Depth 12 -Compress))

$html = @"
<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>VO3LK3R Control Center v5</title>
  <style>
    body { background:#07110c; color:#c8ffd6; font-family:Consolas,monospace; margin:0; }
    header { padding:16px; border-bottom:1px solid #24593c; }
    main { padding:16px; display:grid; gap:14px; }
    .card { border:1px solid #24593c; border-radius:8px; padding:12px; background:#0c1b14; }
    h1,h2 { margin:0 0 8px 0; }
    table { width:100%; border-collapse:collapse; }
    th,td { border:1px solid #24593c; padding:6px; text-align:left; font-size:12px; }
    .muted { color:#8ed3a6; }
    .ok { color:#62ff96; }
    .bad { color:#ff7f7f; }
    code { color:#9dffb9; }
  </style>
</head>
<body>
  <header>
    <h1>VO3LK3R AI Control Center v5</h1>
    <div id="meta" class="muted">Lade Daten...</div>
  </header>
  <main>
    <section class="card">
      <h2>Uebersicht</h2>
      <div id="summary"></div>
    </section>
    <section class="card">
      <h2>Top-Aktionen</h2>
      <table><thead><tr><th>Aktion</th><th>Anzahl</th></tr></thead><tbody id="top-actions"></tbody></table>
    </section>
    <section class="card">
      <h2>Letzte 50 Runs</h2>
      <table><thead><tr><th>Zeit</th><th>Typ</th><th>OK</th><th>Grund</th><th>Datei</th></tr></thead><tbody id="runs"></tbody></table>
    </section>
    <section class="card">
      <h2>Hinweise</h2>
      <p class="muted">Offline-Modus: Wenn Browser-<code>fetch</code> bei <code>file://</code> blockiert, nutzt das Dashboard die eingebetteten Daten aus dem letzten Build.</p>
      <p class="muted">Erneuern: <code>pwsh -NoProfile -ExecutionPolicy Bypass -File .\\01_CORE\\control_center_v5\\build_dashboard.ps1</code></p>
    </section>
  </main>

  <script id="embedded-dashboard" type="application/json">$($summary | ConvertTo-Json -Depth 12)</script>
  <script id="embedded-runs" type="application/json">$($runsLast50 | ConvertTo-Json -Depth 12)</script>
  <script>
    async function loadJson(path, fallbackId) {
      try {
        const res = await fetch(path, { cache: 'no-store' });
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return await res.json();
      } catch {
        const node = document.getElementById(fallbackId);
        return JSON.parse(node.textContent || '{}');
      }
    }

    function render(summary, runs) {
      document.getElementById('meta').textContent = 'Generiert: ' + (summary.generated_at || '-') + ' | Logs: ' + (summary.logs_scanned || 0);

      const s = summary.snapshots || {};
      const t = summary.trust || {};
      document.getElementById('summary').innerHTML =
        '<p>Blocked-Rate: <strong>' + (summary.blocked_rate_percent || 0) + '%</strong></p>' +
        '<p>Snapshots: <strong>' + (s.count || 0) + '</strong> | Letzter Snapshot: <strong>' + (s.last_snapshot_time || '-') + '</strong></p>' +
        '<p>Trust-Score: <strong>' + (t.trust_score ?? '-') + '</strong> | Erfolgreich: <strong>' + (t.successful_runs ?? 0) + '</strong> | Fehler: <strong>' + (t.failed_runs ?? 0) + '</strong> | Policy-Verstoesse: <strong>' + (t.policy_violations ?? 0) + '</strong></p>';

      const topBody = document.getElementById('top-actions');
      topBody.innerHTML = '';
      (summary.top_actions || []).forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = '<td>' + row.action + '</td><td>' + row.count + '</td>';
        topBody.appendChild(tr);
      });

      const runsBody = document.getElementById('runs');
      runsBody.innerHTML = '';
      (runs || []).forEach(r => {
        const tr = document.createElement('tr');
        const cls = r.ok ? 'ok' : 'bad';
        tr.innerHTML =
          '<td>' + (r.timestamp || '-') + '</td>' +
          '<td>' + (r.type || '-') + '</td>' +
          '<td class="' + cls + '">' + (r.ok ? 'ja' : 'nein') + '</td>' +
          '<td>' + (r.reason || '') + '</td>' +
          '<td>' + (r.file || '') + '</td>';
        runsBody.appendChild(tr);
      });
    }

    Promise.all([
      loadJson('./data/dashboard.json', 'embedded-dashboard'),
      loadJson('./data/runs_last_50.json', 'embedded-runs')
    ]).then(([summary, runs]) => render(summary, runs));
  </script>
</body>
</html>
"@

Set-Content -LiteralPath $dashboardHtmlPath -Value $html -Encoding UTF8

$buildLog = [ordered]@{
  ok = $true
  generated_at = (Get-Date -Format o)
  dashboard_json = $dashboardJsonPath
  runs_json = $runsJsonPath
  dashboard_html = $dashboardHtmlPath
  registry_index = $registryPath
  logs_scanned = $totalCount
}
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$buildLogPath = Join-Path $logDir ("dashboard_build_" + $ts + ".json")
Write-JsonFile -Data $buildLog -Path $buildLogPath

Write-Output ("OK dashboard_build json=" + $dashboardJsonPath + " runs=" + $runsJsonPath + " html=" + $dashboardHtmlPath + " log=" + $buildLogPath)
exit 0
