[CmdletBinding()]
param(
  [Parameter(Position = 0)]
  [ValidateSet('audit', 'bootstrap', 'verify', 'autopilot', 'automations-manager-once', 'automations-manager:install', 'automations-manager:install-safe', 'automations-manager:install-active', 'automations-manager:up-safe', 'automations-manager:up-active', 'automations-manager:down', 'automations-manager:uninstall', 'automations-manager:status', 'automations-manager:status-admin', 'automations-manager:status-json', 'automations-manager:status-prometheus', 'automations-manager:snapshot', 'automations-manager:gate', 'automations-manager:doctor', 'automations-manager:run-now', 'automations-manager:pause', 'automations-manager:resume', 'automations-manager:broker-start', 'automations-manager:broker-stop', 'automations-manager:broker-status', 'automations-manager:broker-status-prometheus', 'automations-manager:broker-smoke', 'paths', 'cleanup', 'help', 'doctor', 'doctor:install', 'meta:governor', 'version')]
  [string]$Command = 'help',

  [switch]$Overwrite,

  # cleanup flags
  [switch]$Plan,
  [switch]$IUnderstand,
  [switch]$IncludeVenv,
  [switch]$IncludeNodeModules,
  [switch]$IncludeReports,
  [switch]$IncludeOutput,

  # verify flags
  [switch]$SkipVenv,
  [switch]$SkipDeps,
  [switch]$SkipCompile,
  [switch]$SkipTests,
  [switch]$Smoke,
  [switch]$SkipAudit,
  [switch]$SkipStatepack,
  [switch]$Daily,
  [string]$StrictGate,

  # autopilot flags
  [switch]$Verify,
  [switch]$SkipVerify,
  [switch]$Statepack,
  # mirror verify semantics for autopilot (conflicts with -Statepack)
  [switch]$SkipDaily,
  [switch]$Ingest,
  [string[]]$Connectors,
  [switch]$Content,
  [int]$ContentLimit,
  [switch]$ContentNext,
  [string]$CasePack,
  [string]$CaseId,
  [switch]$ComplianceSnapshot,
  [string]$SnapshotMode,
  [string]$DateFrom,
  [string]$DateTo,
  [string]$SnapshotOut,
  [switch]$BuildStatepack,
  [switch]$BuildSupportpack,
  [switch]$DryRun,
  [string]$Date,
  [string]$Config,
  [string]$SsoTRoot,
  [switch]$Reprocess,
  [int]$Limit,
  [string]$Only,
  [switch]$NoDigest,
  [switch]$Json,

  [Alias('Input')]
  [string]$InputPath = 'data/input.txt',
  [string]$Out = 'output',
  [string]$StatepackOut = 'exports',
  [string]$StatepackPrefix = 'VO3LK3R_STATEPACK',
  [switch]$CI,

  # Bypass interactive confirmation prompts for dangerous operations (use in CI or scripts)
  [switch]$Force
)

$ErrorActionPreference = 'Stop'

# Ensure correlation ID for this CLI run (Phase 5 P0)
if (-not $env:VO3LKR_RUN_ID) {
  $env:VO3LKR_RUN_ID = [guid]::NewGuid().ToString()
  Write-Host "Auto-generated VO3LKR_RUN_ID: $env:VO3LKR_RUN_ID" -ForegroundColor Gray
}

$folderSpecPath = Join-Path $PSScriptRoot 'vo3lkr_folders.ps1'
try {
  . $folderSpecPath
  $FolderSpec = Get-Vo3lkrFolderSpec
}
catch {
  throw "Failed to load folder spec: $folderSpecPath. Error: $($_.Exception.Message)"
}

function Get-RepoRoot {
  param(
    [Parameter(Mandatory = $true)][string]$ScriptRoot
  )

  $scriptRootResolved = (Resolve-Path -LiteralPath $ScriptRoot).Path

  try {
    $gitRoot = (& git -C $scriptRootResolved rev-parse --show-toplevel 2>$null)
    if ($LASTEXITCODE -eq 0 -and $gitRoot) {
      return (Resolve-Path -LiteralPath $gitRoot.Trim()).Path
    }
  }
  catch {
    # ignore; fallback below
  }

  return $scriptRootResolved
}

function Try-Detect-Vo3lkrRoot {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  # Expected repo location: <Vo3lk3r>\02_PROJECTS\vo3lkr-setup-check
  $projectsDir = Split-Path -Parent $RepoRoot
  if ((Split-Path -Leaf $projectsDir) -ine '02_PROJECTS') {
    return $null
  }

  $candidate = Split-Path -Parent $projectsDir
  if (-not $candidate) {
    return $null
  }

  return (Resolve-Path -LiteralPath $candidate).Path
}

function Assert-Vo3lkrRootOrExplain {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$DetectedVo3lkrRoot
  )

  if ($DetectedVo3lkrRoot) {
    return
  }

  Write-Host "[WARN] Repo is not under '<Vo3lk3r>\\02_PROJECTS\\...'." -ForegroundColor Yellow
  Write-Host "[INFO] Using a local output root instead:" -ForegroundColor Yellow
  Write-Host "       $(Join-Path $RepoRoot 'Vo3lk3r')" -ForegroundColor Yellow
}

function New-DirectoryIfMissing {
  param(
    [Parameter(Mandatory = $true)][string]$Path
  )

  if (-not (Test-Path -LiteralPath $Path)) {
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
  }
}

function Mask-PathForSummary {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$Path,
    [switch]$DebugPaths
  )

  if (-not $Path) { return '' }

  try {
    $full = [System.IO.Path]::GetFullPath($Path)
  }
  catch {
    return $Path
  }

  if ($DebugPaths) { return $full }

  if ($full.StartsWith($RepoRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    $rel = $full.Substring($RepoRoot.Length).TrimStart('\', '/')
    if (-not $rel) { return '.' }
    return $rel
  }

  return (Split-Path -Leaf $full)
}

function Invoke-Vo3lkrCleanup {
  [CmdletBinding()]
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [switch]$Plan,
    [switch]$IUnderstand,
    [switch]$IncludeVenv,
    [switch]$IncludeNodeModules,
    [switch]$IncludeReports,
    [switch]$IncludeOutput
  )

  $ErrorActionPreference = "Stop"

  if (-not (Test-Path -LiteralPath (Join-Path $RepoRoot ".git"))) {
    throw "cleanup: Refusing to run outside a git repo (.git not found): $RepoRoot"
  }

  $rootFull = [System.IO.Path]::GetFullPath($RepoRoot)

  $targetsRel = @(
    "output\temp\",
    "output\cache\",
    "data\outbox\",
    "output_smoke_outbox\",
    "output_fixture_outbox\",
    "output\_locks"
  )

  if ($IncludeReports) { $targetsRel += "reports" }
  if ($IncludeOutput) { $targetsRel += "output" }
  if ($IncludeVenv) { $targetsRel += ".venv" }
  if ($IncludeNodeModules) { $targetsRel += "node_modules" }

  $targetsAbs = @()
  foreach ($rel in $targetsRel) {
    $abs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $rel))
    if (-not $abs.StartsWith($rootFull, [System.StringComparison]::OrdinalIgnoreCase)) {
      throw "cleanup: Refusing target outside RepoRoot: $abs"
    }
    $targetsAbs += $abs
  }

  Write-Host ""
  Write-Host "=== VO3LK3R CLEANUP PLAN ===" -ForegroundColor Cyan
  Write-Host "RepoRoot: $RepoRoot" -ForegroundColor Cyan
  Write-Host ("IncludeOutput={0} IncludeReports={1} IncludeVenv={2} IncludeNodeModules={3}" -f `
      $IncludeOutput.IsPresent, $IncludeReports.IsPresent, $IncludeVenv.IsPresent, $IncludeNodeModules.IsPresent) -ForegroundColor Cyan
  Write-Host ""

  foreach ($p in $targetsAbs) {
    if (Test-Path -LiteralPath $p) {
      $bytes = 0
      try {
        $bytes = (Get-ChildItem -LiteralPath $p -Recurse -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
        if (-not $bytes) { $bytes = 0 }
      }
      catch { $bytes = 0 }
      Write-Host ("- WILL DELETE: {0}  ({1} MB)" -f $p, ([Math]::Round($bytes / 1MB, 2))) -ForegroundColor Yellow
    }
    else {
      Write-Host ("- SKIP (missing): {0}" -f $p) -ForegroundColor DarkGray
    }
  }

  Write-Host ""
  if ($Plan -or -not $IUnderstand) {
    Write-Host "Plan only. To execute, re-run with -IUnderstand." -ForegroundColor Yellow
    return
  }

  Write-Host "EXECUTING CLEANUP..." -ForegroundColor Cyan
  foreach ($p in $targetsAbs) {
    if (Test-Path -LiteralPath $p) {
      Remove-Item -LiteralPath $p -Recurse -Force -ErrorAction Stop
      Write-Host ("- DELETED: {0}" -f $p) -ForegroundColor Green
    }
  }
  Write-Host "CLEANUP DONE." -ForegroundColor Green
}

function Write-AutopilotRunRow {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$RunId,
    [Parameter(Mandatory = $true)][string]$Timestamp,
    [Parameter(Mandatory = $true)][psobject]$Counts,
    [string]$ReasonCode,
    [bool]$WorkDone,
    [string]$SummaryPath
  )

  $regPath = Join-Path $RepoRoot '01_SYSTEM/registers/autopilot_runs.csv'
  $dir = Split-Path -Parent $regPath
  New-DirectoryIfMissing -Path $dir

  $header = 'run_id,ts,reason_code,work_done,ingested_count,queued_count,built_count,casepacks_count,errors_count,summary_relpath'
  if (-not (Test-Path -LiteralPath $regPath)) {
    Set-Content -LiteralPath $regPath -Value $header -Encoding utf8
  }

  $summaryRel = $SummaryPath
  try {
    $full = [System.IO.Path]::GetFullPath($SummaryPath)
    $repoFull = [System.IO.Path]::GetFullPath($RepoRoot)
    if ($full.StartsWith($repoFull, [System.StringComparison]::OrdinalIgnoreCase)) {
      $summaryRel = $full.Substring($repoFull.Length).TrimStart('\', '/')
    }
    else {
      $summaryRel = Split-Path -Leaf $SummaryPath
    }
  }
  catch { $summaryRel = $SummaryPath }

  $row = @(
    $RunId,
    $Timestamp,
    ($ReasonCode ?? ''),
    ([int]($WorkDone)),
    ([int]($Counts.ingested ?? 0)),
    ([int]($Counts.queued ?? 0)),
    ([int]($Counts.built ?? 0)),
    ([int]($Counts.casepacks ?? 0)),
    ([int]($Counts.errors ?? 0)),
    $summaryRel
  ) -join ','

  Add-Content -LiteralPath $regPath -Value $row -Encoding utf8
  return $regPath
}

function New-CanonicalAutopilotSummary {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$RunDir,
    [Parameter(Mandatory = $true)][datetime]$StartedAt,
    [Parameter(Mandatory = $true)][datetime]$FinishedAt,
    [Parameter(Mandatory = $true)][hashtable[]]$Steps,
    [Parameter(Mandatory = $true)][hashtable]$Counts,
    [Parameter(Mandatory = $true)][string]$Status,
    [Parameter(Mandatory = $false)][array]$Outputs,
    [string]$FailureStep,
    [string]$FailureMessage,
    [string]$FailureCommand
  )

  # run_id: prefer existing folder name timestamp, else derive from StartedAt
  $run_id = Split-Path -Leaf $RunDir
  if (-not $run_id) { $run_id = $StartedAt.ToString("yyyyMMdd_HHmmss") }

  # Ensure counts object with stable keys
  $canonCounts = [ordered]@{
    ingested_count  = [int]($Counts.ingested_count ?? 0)
    queued_count    = [int]($Counts.queued_count ?? 0)
    built_count     = [int]($Counts.built_count ?? 0)
    casepacks_count = [int]($Counts.casepacks_count ?? 0)
    errors_count    = [int]($Counts.errors_count ?? 0)
  }

  # Derive reason_code/work_done
  $workSum = $canonCounts.ingested_count + $canonCounts.built_count + $canonCounts.casepacks_count
  $reason_code = if ($Status -eq "fail") { "FAIL" } elseif ($workSum -gt 0) { "OK" } else { "NO_INPUTS" }
  $work_done = ($workSum -gt 0)

  # Rel summary paths
  $summary_json_rel = Join-Path "output" ("AUTOPILOT_SUMMARY_{0}.json" -f $run_id) | ForEach-Object { $_ -replace "\\", "/" }
  $summary_md_rel = Join-Path "output" ("AUTOPILOT_SUMMARY_{0}.md" -f $run_id) | ForEach-Object { $_ -replace "\\", "/" }

  # Normalize step durations/exit codes
  $canonSteps = @()
  foreach ($st in $Steps) {
    $canonSteps += [ordered]@{
      name       = [string]($st.name ?? "")
      status     = [string]($st.status ?? "")
      duration_s = [double]($st.duration_s ?? 0)
      exit_code  = [int]($st.exit_code ?? 0)
      notes      = [string]($st.notes ?? "")
    }
  }

  return [ordered]@{
    run_id           = $run_id
    status           = $Status
    started_at       = $StartedAt.ToString("o")
    finished_at      = $FinishedAt.ToString("o")

    reason_code      = $reason_code
    work_done        = $work_done
    counts           = $canonCounts

    run_dir_rel      = ($RunDir.Replace($RepoRoot, "").TrimStart("\") -replace "\\", "/")
    summary_json_rel = $summary_json_rel
    summary_md_rel   = $summary_md_rel

    steps            = $canonSteps
    outputs          = if ($Outputs) { $Outputs } else { @() }

    failure_step     = $(if ($Status -eq "fail") { $FailureStep } else { "" })
    failure_message  = $(if ($Status -eq "fail") { $FailureMessage } else { "" })
    failure_command  = $(if ($Status -eq "fail") { $FailureCommand } else { "" })
  }
}

function Invoke-ExternalOrThrow {
  param(
    [Parameter(Mandatory = $true)][string]$StepName,
    [Parameter(Mandatory = $true)][string]$Command,
    [string[]]$Args,
    [ref]$Steps,
    [ref]$Outputs
  )

  $cmdDisplay = $Command
  if ($Args -and $Args.Count -gt 0) { $cmdDisplay = "$Command " + ($Args -join ' ') }
  $start = Get-Date
  Write-Host ("[RUN] {0} -> {1}" -f $StepName, $cmdDisplay) -ForegroundColor Cyan
  $global:LASTEXITCODE = 0
  $result = & $Command @Args
  $exit = $global:LASTEXITCODE
  $dur = [Math]::Round((Get-Date - $start).TotalSeconds, 2)
  if ($exit -ne 0) {
    $Steps.Value += @{ name = $StepName; status = 'fail'; duration_s = $dur; exit_code = $exit; command = $cmdDisplay; notes = '' }
    throw "Step '$StepName' failed (exit $exit) cmd=$cmdDisplay"
  }

  $Steps.Value += @{ name = $StepName; status = 'ok'; duration_s = $dur; exit_code = $exit; command = $cmdDisplay; notes = '' }
  if ($null -ne $result) { $Outputs.Value += $result }
  return @{ exit_code = $exit; duration_s = $dur; output = $result; command = $cmdDisplay }
}

function Assert-PatchesSizeGuard {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $patchesDir = Join-Path $RepoRoot 'patches'
  if (-not (Test-Path -LiteralPath $patchesDir)) {
    return
  }

  $maxMb = 25
  $raw = ($env:VO3LK3R_PATCH_MAX_MB ?? '').Trim()
  if ($raw) {
    $parsed = 0
    if (-not [int]::TryParse($raw, [ref]$parsed)) {
      throw "VO3LK3R_PATCH_MAX_MB must be an integer. Given: '$raw'"
    }
    if ($parsed -lt 1) {
      throw "VO3LK3R_PATCH_MAX_MB must be >= 1. Given: '$raw'"
    }
    $maxMb = $parsed
  }

  [int64]$maxBytes = [int64]$maxMb * 1MB

  $bad = @(
    Get-ChildItem -LiteralPath $patchesDir -Recurse -File -Force -ErrorAction SilentlyContinue |
    Where-Object { $_.Length -gt $maxBytes } |
    Sort-Object @(
      @{ Expression = 'Length'; Descending = $true },
      @{ Expression = 'FullName'; Descending = $false }
    )
  )

  if ($bad.Count -gt 0) {
    $bad |
    Select-Object FullName, @{ n = 'MB'; e = { [math]::Round($_.Length / 1MB, 1) } } |
    Format-Table -AutoSize |
    Out-String |
    Write-Host

    throw 'Oversized file(s) in patches/ detected; move to archive/exports and rerun.'
  }

  Write-Host "[OK] patches size guard ($maxMb MB)" -ForegroundColor Green
}

function Write-TextFileWithBackup {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$Content,
    [switch]$Overwrite
  )

  $dir = Split-Path -Parent $Path
  New-DirectoryIfMissing -Path $dir

  if (Test-Path -LiteralPath $Path) {
    if (-not $Overwrite) {
      Write-Host "[SKIP] Exists: $Path (use -Overwrite to replace)" -ForegroundColor Yellow
      return
    }

    $stamp = Get-Date -Format 'yyyy-MM-dd_HHmmss'
    $backupPath = "$Path.bak.$stamp"
    Copy-Item -LiteralPath $Path -Destination $backupPath -Force
    Write-Host "[BACKUP] $backupPath" -ForegroundColor DarkGray
  }

  # pwsh: utf8 is UTF-8 without BOM
  Set-Content -LiteralPath $Path -Value $Content -Encoding utf8
  Write-Host "[WRITE] $Path" -ForegroundColor Green
}

function Write-TextFile {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$Content,
    [switch]$Overwrite
  )

  $dir = Split-Path -Parent $Path
  New-DirectoryIfMissing -Path $dir

  if (Test-Path -LiteralPath $Path) {
    if (-not $Overwrite) {
      Write-Host "[SKIP] Exists: $Path (use -Overwrite to replace)" -ForegroundColor Yellow
      return
    }
  }

  Set-Content -LiteralPath $Path -Value $Content -Encoding utf8
  Write-Host "[WRITE] $Path" -ForegroundColor Green
}

function New-SupportPack {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$RunId,
    [Parameter(Mandatory = $true)][string]$FailureStep,
    [Parameter(Mandatory = $true)][string]$ErrorMessage,
    [int]$ExitCode = 1,
    [string]$StatepackPath,
    [string]$AutopilotDir
  )

  $supportRoot = Join-Path $RepoRoot 'output/supportpacks'
  New-DirectoryIfMissing -Path $supportRoot
  $tmpDir = Join-Path $supportRoot ("tmp_" + $RunId)
  if (Test-Path -LiteralPath $tmpDir) { Remove-Item -LiteralPath $tmpDir -Recurse -Force -ErrorAction SilentlyContinue }
  New-Item -ItemType Directory -Path $tmpDir -Force | Out-Null

  $addIf = {
    param($path, $destSub)
    if (-not $path) { return }
    if (-not (Test-Path -LiteralPath $path)) { return }
    $dest = Join-Path $tmpDir $destSub
    New-DirectoryIfMissing -Path (Split-Path -Parent $dest)
    if (Test-Path -LiteralPath $path -PathType Container) {
      Copy-Item -LiteralPath $path -Destination $dest -Recurse -Force
    }
    else {
      Copy-Item -LiteralPath $path -Destination $dest -Force
    }
  }

  # Collect artifacts
  & $addIf (Join-Path $RepoRoot 'output\AUTOPILOT_SUMMARY.json') 'autopilot\AUTOPILOT_SUMMARY.json'
  & $addIf (Join-Path $RepoRoot 'output\AUTOPILOT_SUMMARY.md') 'autopilot\AUTOPILOT_SUMMARY.md'
  if ($AutopilotDir -and (Test-Path -LiteralPath $AutopilotDir)) {
    & $addIf $AutopilotDir 'autopilot\run'
  }
  & $addIf (Join-Path $RepoRoot 'output\statepack_last.json') 'statepack\statepack_last.json'
  if ($StatepackPath) {
    & $addIf $StatepackPath ('statepack\' + (Split-Path -Leaf $StatepackPath))
  }
  & $addIf (Join-Path $RepoRoot '01_SYSTEM\config\autopilot.json') 'config\autopilot.json'
  & $addIf (Join-Path $RepoRoot '01_SYSTEM\registers') 'registers'

  # Report
  $branch = ''
  try { $branch = (& git -C $RepoRoot rev-parse --abbrev-ref HEAD 2>$null).Trim() } catch { $branch = '' }
  $headSha = ''
  try { $headSha = (& git -C $RepoRoot rev-parse --short HEAD 2>$null).Trim() } catch { $headSha = '' }
  $ts = (Get-Date).ToString('o')
  $report = @"
# Support Pack
- RunId: $RunId
- Timestamp: $ts
- RepoRoot: $RepoRoot
- Branch: $branch
- HEAD: $headSha
- FailureStep: $FailureStep
- ExitCode: $ExitCode
- Error: $ErrorMessage
- StatepackPath: $StatepackPath

## Quick Commands
- git status
- git log -1
- pwsh ./vo3lkr.ps1 autopilot -Verify -Statepack -SkipDaily

## Checklist
- Prüfe AUTOPILOT_SUMMARY.json/.md im Pack.
- Prüfe statepack_last.json und das ZIP.
- Prüfe registers/config auf fehlende Felder.
- Repliziere den Run mit obigem Befehl.
"@
  $reportPath = Join-Path $tmpDir 'supportpack_report.md'
  Set-Content -LiteralPath $reportPath -Value $report -Encoding UTF8

  $zipPath = Join-Path $supportRoot ("SUPPORTPACK_{0}.zip" -f $RunId)
  if (Test-Path -LiteralPath $zipPath) { Remove-Item -LiteralPath $zipPath -Force }
  Compress-Archive -Path (Join-Path $tmpDir '*') -DestinationPath $zipPath -Force -CompressionLevel Optimal
  if (-not (Test-Path -LiteralPath $zipPath)) { throw "Supportpack zip not created: $zipPath" }
  Remove-Item -LiteralPath $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
  Write-Host "[OK] Supportpack: $zipPath" -ForegroundColor Cyan
  return $zipPath
}
function Get-RegisterSchemaJson {
  param(
    [Parameter(Mandatory = $true)][string]$RegisterName,
    [Parameter(Mandatory = $true)][string[]]$Columns
  )

  $props = @{}
  foreach ($c in $Columns) {
    $col = $c.Trim()
    if (-not $col) { continue }

    if ($col -match '(_at)$' -or $col -in @('opened_at', 'created_at')) {
      $props[$col] = @{ type = 'string'; format = 'date-time' }
    }
    elseif ($col -eq 'price') {
      $props[$col] = @{ type = 'number' }
    }
    else {
      $props[$col] = @{ type = 'string' }
    }
  }

  $schemaObj = @{
    '$schema'            = 'http://json-schema.org/draft-07/schema#'
    title                = "Vo3lk3r register: $RegisterName"
    type                 = 'object'
    properties           = $props
    required             = @($Columns)
    additionalProperties = $false
  }

  return ($schemaObj | ConvertTo-Json -Depth 20)
}

function Get-DocContent {
  param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][string]$Vo3lkrRoot
  )

  $generatedAt = (Get-Date).ToString('s')
  $rootHint = $Vo3lkrRoot

  function Set-TemplateTokens([string]$template) {
    return $template.Replace('{{GENERATED_AT}}', $generatedAt).Replace('{{ROOT}}', $rootHint)
  }

  switch ($Name) {
    'BASE_SYSTEM.md' {
      $tpl = @'
# Vo3lk3r — BASE SYSTEM (Plans & Goals)

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## 1) Mission (North Star)
Build a stable, auditable system that turns attention into assets:
- publish value consistently
- capture leads
- convert into products/services
- measure everything (KPI-first)

## 2) Operating Rules (Non-negotiable)
- One main objective at a time.
- Weekly review cadence; daily execution.
- Everything must be trackable: task -> output -> KPI.
- Automation before hiring; templates before customization.

## 3) Folder Structure (foundation)
Target top-level layout under `Vo3lk3r/`:
- `01_SYSTEM/` (governance, plans, KPIs, workflows)
    - `base/` (this folder)
    - `legal/` (contracts, disclaimers, compliance notes)
    - `kpi/` (exports, snapshots)
    - `workflows/` (runbooks)
    - `monetization/` (offer + funnel docs)
- `02_PROJECTS/` (code, experiments, product builds)

Notes:
- `02_PROJECTS/` remains the build zone.
- `01_SYSTEM/` remains the control zone.

## 4) Master Goals (12-month)
- Audience: build reliable distribution (email + platform reach).
- Products: 3 SKUs live (1 PDF, 1 template pack, 1 service/productized offering).
- Revenue: diversified pipeline (Affiliate + Shopify + PDF products).
- Operations: repeatable weekly cycle; fully documented.

## 5) Priorities (what wins)
1) Distribution (content + email)
2) Conversion assets (landing pages + lead magnets)
3) Product fulfillment (PDF pipeline + templates)
4) Optimization (KPI loops + automation)

## 6) Governance (what gets reviewed)
Weekly (30 min):
- KPI snapshot (see KPI.md)
- backlog grooming (see tasks_backlog.md)
- ship list (what shipped)
- next 7-day plan

Daily (10 min):
- 1 output shipped OR 1 blocker removed.

'@
      return Set-TemplateTokens $tpl
    }
    'ROADMAP.md' {
      $tpl = @'
# Vo3lk3r — 30/90/180-Day Roadmap

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## 30 Days (Stabilize)
Goal: one reliable loop from idea -> publish -> capture -> track.

Deliverables:
- Base docs created (this folder)
- KPI definitions + weekly snapshot routine
- Lead capture: 1 landing page + 1 lead magnet (PDF)
- Content engine: 2 posts/week + 1 newsletter/week
- Automation: audit + bootstrap commands working

Exit criteria:
- KPI baseline recorded weekly
- 1 lead magnet shipped
- 1 simple funnel live

## 90 Days (Monetize)
Goal: first repeatable revenue from 2 channels.

Deliverables:
- Affiliate pipeline: 10 offers tracked, 3 promoted consistently
- Shopify: store skeleton + 1 digital product listing live
- PDF product pipeline: templates + generation workflow
- Legal/admin tracker running (contracts, invoices, compliance)

Exit criteria:
- Revenue recorded weekly
- At least 2 pipeline sources producing conversions

## 180 Days (Scale)
Goal: scale what works, cut what doesn’t.

Deliverables:
- 3 product SKUs live (PDF, template pack, service)
- KPI dashboard shows trend improvements
- Automation reduces manual work (content scheduling, reporting)
- Quarterly review + reset process documented

Exit criteria:
- Consistent monthly output cadence
- Predictable funnel metrics (traffic -> leads -> sales)

'@
      return Set-TemplateTokens $tpl
    }
    'KPI.md' {
      $tpl = @'
# Vo3lk3r — KPI Dashboard (Definitions + Targets)

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## Core KPIs (weekly)
Track as a simple table in weekly notes or export to `01_SYSTEM/kpi/`.

### Distribution
- `posts_shipped`: count/week (target: 2)
- `newsletter_shipped`: count/week (target: 1)
- `reach_total`: total views/impressions/week

### Audience
- `email_subscribers`: total + net change/week
- `email_open_rate`: %
- `email_click_rate`: %

### Conversion
- `landing_visits`: /week
- `leads`: /week
- `lead_conversion_rate`: leads / visits

### Monetization
- `revenue_total`: /week
- `affiliate_revenue`: /week
- `shopify_revenue`: /week
- `pdf_product_revenue`: /week
- `conversion_rate_sales`: sales / visits

### Operations
- `hours_deep_work`: /week
- `automation_minutes_saved`: /week (estimate)
- `cycle_time_publish`: idea -> publish (days)

## Targets (first 90 days)
- Leads: 5–20/week (ramp)
- Revenue: first consistent weekly revenue (any amount)
- Output: 3 ships/week minimum (content + product work)

## KPI Snapshot Template
Date: YYYY-MM-DD
- posts_shipped:
- newsletter_shipped:
- email_subscribers:
- landing_visits:
- leads:
- revenue_total:
- affiliate_revenue:
- shopify_revenue:
- pdf_product_revenue:
- hours_deep_work:
Notes:
- Wins:
- Blockers:
- Next actions:

'@
      return Set-TemplateTokens $tpl
    }
    'WORKFLOWS.md' {
      $tpl = @'
# Vo3lk3r — Workflows (Runbooks + Automation)

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## 1) Audit Workflow (existing)
Purpose: validate machine + tools + required folders.

Command:
- `pwsh ./vo3lkr.ps1 audit`

Expected:
- tool versions printed
- folder check printed
- extension check printed

## 2) Bootstrap Workflow (new)
Purpose: generate the Plans & Goals foundation under `01_SYSTEM/base/`.

Command:
- `pwsh ./vo3lkr.ps1 bootstrap -Overwrite`

Outputs (written to `01_SYSTEM/base/`):
- BASE_SYSTEM.md
- ROADMAP.md
- WORKFLOWS.md
- KPI.md
- tasks_backlog.md

## 3) Monetization Pipelines (operational)
### Affiliate
- Weekly: pick 1 offer to promote + 1 supporting content piece
- Track: clicks, conversions, revenue per offer
- Asset checklist: short link + disclosure + landing page

### Shopify (digital)
- Store skeleton: policies, product template, checkout test
- Product loop: draft -> assets -> listing -> launch -> iterate

### PDF Products
- Template-based PDFs (ReportLab) as deliverables
- Workflow: template JSON -> generate -> QA -> publish

## 4) Legal/Admin Tracker (minimal)
Track in `tasks_backlog.md` until a dedicated tool exists.

Checklist items:
- affiliate disclosure on pages/emails
- invoice & receipt archive location
- product terms / refund policy

## 5) Automation Workflows (rules)
- Automate repeat tasks first (reporting, checks, document generation)
- Prefer one-click VS Code tasks where possible
- Keep outputs versioned or timestamped

'@
      return Set-TemplateTokens $tpl
    }
    'tasks_backlog.md' {
      $tpl = @'
# Vo3lk3r — Tasks Backlog (Single Source)

Generated: {{GENERATED_AT}}
Root: {{ROOT}}

## Now (next 7 days)
- [ ] Run `pwsh ./vo3lkr.ps1 audit` and fix missing tools/folders
- [ ] Ship 1 lead magnet (PDF) + landing page draft
- [ ] Create KPI snapshot for this week (see KPI.md)
- [ ] Decide 1 affiliate offer + create disclosure snippet

## Next (30 days)
- [ ] Publish cadence: 2 posts/week + 1 newsletter/week
- [ ] Set up Shopify skeleton (policies + digital product placeholder)
- [ ] Define 3 product ideas + pick 1 to build first
- [ ] Add weekly KPI export to `01_SYSTEM/kpi/` (manual is fine)

## 90-day build-out
- [ ] Launch 1 PDF product on Shopify
- [ ] Create affiliate tracking sheet + weekly review ritual
- [ ] Improve automation: one-click tasks for generation + checks

## Parking Lot
- [ ] Add a lightweight dashboard generator (optional)
- [ ] Add templates for legal/admin checklists

'@
      return Set-TemplateTokens $tpl
    }
    default {
      throw "Unknown doc name: $Name"
    }
  }
}

function Invoke-Audit {
  param(
    [Parameter(Mandatory = $true)][string]$Vo3lkrRoot,
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$Out = "output"
  )

  Assert-PatchesSizeGuard -RepoRoot $RepoRoot

  function Sync-SsotBaselineIfMissing {
    param(
      [Parameter(Mandatory = $true)][string]$RepoRoot,
      [Parameter(Mandatory = $true)][string]$SsotRoot
    )

    $repoSsotRoot = Join-Path $RepoRoot '01_SYSTEM'
    $repoRegisters = Join-Path $repoSsotRoot 'registers'
    $repoSchemas = Join-Path $repoSsotRoot 'schemas'

    $targetRegisters = Join-Path $SsotRoot 'registers'
    $targetSchemas = Join-Path $SsotRoot 'schemas'
    New-DirectoryIfMissing -Path $targetRegisters
    New-DirectoryIfMissing -Path $targetSchemas

    foreach ($reg in $FolderSpec.Registers) {
      $srcCsv = Join-Path $repoRegisters ("{0}.csv" -f $reg.Name)
      $srcSchema = Join-Path $repoSchemas ("{0}.schema.json" -f $reg.Name)
      $dstCsv = Join-Path $targetRegisters ("{0}.csv" -f $reg.Name)
      $dstSchema = Join-Path $targetSchemas ("{0}.schema.json" -f $reg.Name)

      if ((Test-Path -LiteralPath $srcCsv) -and (-not (Test-Path -LiteralPath $dstCsv))) {
        Copy-Item -LiteralPath $srcCsv -Destination $dstCsv -Force
      }
      if ((Test-Path -LiteralPath $srcSchema) -and (-not (Test-Path -LiteralPath $dstSchema))) {
        Copy-Item -LiteralPath $srcSchema -Destination $dstSchema -Force
      }
    }
  }

  # If a global SSOT exists, keep it in sync with the repo baseline for required registers/schemas.
  # This keeps the verify/audit gate green when new mandatory registers are added.
  $candidateGlobalSsot = Join-Path $Vo3lkrRoot '01_SYSTEM'
  if (Test-Path -LiteralPath $candidateGlobalSsot) {
    Sync-SsotBaselineIfMissing -RepoRoot $RepoRoot -SsotRoot $candidateGlobalSsot
  }

  $auditScript = Join-Path $PSScriptRoot 'check.ps1'
  if (-not (Test-Path -LiteralPath $auditScript)) {
    throw "Audit script not found: $auditScript"
  }

  Write-Host "=== VO3LK3R AUDIT ===" -ForegroundColor Cyan
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $auditScript

  # System foundation checks (created by bootstrap)
  Write-Host "`n--- System Foundation Check ---" -ForegroundColor Cyan

  foreach ($name in $FolderSpec.RootFolders) {
    $p = Join-Path $Vo3lkrRoot $name
    if (Test-Path -LiteralPath $p) {
      Write-Host "[OK] $p" -ForegroundColor Green
    }
    else {
      Write-Host "[MISSING] $p" -ForegroundColor Yellow
    }
  }

  foreach ($rel in $FolderSpec.SystemSubfolders) {
    $p = Join-Path $Vo3lkrRoot $rel
    if (Test-Path -LiteralPath $p) {
      Write-Host "[OK] $p" -ForegroundColor Green
    }
    else {
      Write-Host "[MISSING] $p (run: $($FolderSpec.BootstrapHint))" -ForegroundColor Yellow
    }
  }

  $baseDir = Join-Path $Vo3lkrRoot '01_SYSTEM\base'
  foreach ($doc in $FolderSpec.BaseDocs) {
    $p = Join-Path $baseDir $doc
    if (Test-Path -LiteralPath $p) {
      Write-Host "[OK] $p" -ForegroundColor Green
    }
    else {
      Write-Host "[MISSING] $p (run: $($FolderSpec.BootstrapHint))" -ForegroundColor Yellow
    }
  }

  function Assert-SsotRegistersStrict {
    param(
      [Parameter(Mandatory = $true)][string]$SsotRoot,
      [Parameter(Mandatory = $true)][string]$Label
    )

    $registersDir = Join-Path $SsotRoot 'registers'
    $schemasDir = Join-Path $SsotRoot 'schemas'

    $errors = New-Object System.Collections.Generic.List[string]

    if (-not (Test-Path -LiteralPath $registersDir)) {
      $errors.Add("Missing registers directory ($Label): $registersDir (run: $($FolderSpec.BootstrapHint))")
    }
    if (-not (Test-Path -LiteralPath $schemasDir)) {
      $errors.Add("Missing schemas directory ($Label): $schemasDir (run: $($FolderSpec.BootstrapHint))")
    }

    foreach ($reg in $FolderSpec.Registers) {
      $csvPath = Join-Path $registersDir ("{0}.csv" -f $reg.Name)
      $schemaPath = Join-Path $schemasDir ("{0}.schema.json" -f $reg.Name)

      if (-not (Test-Path -LiteralPath $csvPath)) {
        $errors.Add("Missing register CSV ($Label): $csvPath (run: $($FolderSpec.BootstrapHint))")
        continue
      }
      if (-not (Test-Path -LiteralPath $schemaPath)) {
        $errors.Add("Missing schema JSON ($Label): $schemaPath (run: $($FolderSpec.BootstrapHint))")
        continue
      }

      $header = ''
      try {
        $header = (Get-Content -LiteralPath $csvPath -TotalCount 1 -ErrorAction Stop) -join ''
        $header = $header.Trim()
      }
      catch {
        $header = ''
      }

      if (-not $header) {
        $errors.Add("Invalid CSV header (empty) ($Label): $csvPath")
        continue
      }

      $headerCols = @($header -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
      if (-not $headerCols -or $headerCols.Count -eq 0) {
        $errors.Add("Invalid CSV header (no columns) ($Label): $csvPath")
        continue
      }

      $schema = $null
      try {
        $schema = (Get-Content -LiteralPath $schemaPath -Raw -ErrorAction Stop | ConvertFrom-Json)
      }
      catch {
        $errors.Add("Invalid schema JSON (cannot parse) ($Label): $schemaPath")
        continue
      }

      $required = @()
      try {
        if ($schema.required) {
          $required = @($schema.required | ForEach-Object { "$_".Trim() } | Where-Object { $_ })
        }
      }
      catch {
        $required = @()
      }

      if (-not $required -or $required.Count -eq 0) {
        $errors.Add("Schema has no required fields ($Label): $schemaPath")
        continue
      }

      if ($headerCols.Count -ne $required.Count) {
        $errors.Add("Header/schema length mismatch ($Label) for '$($reg.Name)': $csvPath (header=$($headerCols.Count)) vs $schemaPath (required=$($required.Count))")
        continue
      }

      $orderMismatch = $false
      for ($i = 0; $i -lt $required.Count; $i++) {
        if ($headerCols[$i] -ne $required[$i]) {
          $orderMismatch = $true
          break
        }
      }

      if ($orderMismatch) {
        $errors.Add("Header/schema order mismatch ($Label) for '$($reg.Name)': header must equal schema.required in exact order")
        continue
      }

      Write-Host "[OK] $Label/$($reg.Name) -> header matches schema.required (strict order)" -ForegroundColor Green
    }

    if ($errors.Count -gt 0) {
      foreach ($e in $errors) {
        Write-Host "[FAIL] $e" -ForegroundColor Red
      }
      throw "SSOT / Registers validation failed ($Label). Run: $($FolderSpec.BootstrapHint)"
    }
  }

  Write-Host "`n--- SSOT / Registers (repo baseline) ---" -ForegroundColor Cyan
  $ssotRootRepo = Join-Path $RepoRoot '01_SYSTEM'
  Assert-SsotRegistersStrict -SsotRoot $ssotRootRepo -Label 'repo'

  # Validate the resolved SSOT root: prefer global <Vo3lk3r>\01_SYSTEM when present; otherwise fall back to repo baseline.
  $ssotRootResolved = Join-Path $Vo3lkrRoot '01_SYSTEM'
  if (-not (Test-Path -LiteralPath $ssotRootResolved)) {
    $ssotRootResolved = $ssotRootRepo
  }
  Write-Host "`n--- SSOT / Registers (resolved ssot-root) ---" -ForegroundColor Cyan
  Assert-SsotRegistersStrict -SsotRoot $ssotRootResolved -Label 'ssot-root'

  # Generate AUDIT_SUMMARY.json for evaluators
  $summary = [ordered]@{
    timestamp = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss")
    status    = "pass"
    checks    = @(
      @{ name = "ssot_registers_strict"; status = "ok"; details = "All mandatory registers valid" }
    )
  }

  $outAbs = if ([System.IO.Path]::IsPathRooted($Out)) { $Out } else { Join-Path $RepoRoot $Out }
  New-DirectoryIfMissing -Path $outAbs
  $summaryPath = Join-Path $outAbs "AUDIT_SUMMARY.json"
  $summary | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $summaryPath -Encoding utf8
  Write-Host "[AUDIT] Summary written: $summaryPath" -ForegroundColor Cyan
}

function Invoke-Bootstrap {
  param(
    [Parameter(Mandatory = $true)][string]$Vo3lkrRoot,
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [switch]$Overwrite
  )

  foreach ($name in $FolderSpec.RootFolders) {
    New-DirectoryIfMissing -Path (Join-Path $Vo3lkrRoot $name)
  }

  foreach ($rel in $FolderSpec.SystemSubfolders) {
    New-DirectoryIfMissing -Path (Join-Path $Vo3lkrRoot $rel)
  }

  $baseDir = Join-Path $Vo3lkrRoot '01_SYSTEM\base'

  foreach ($doc in $FolderSpec.BaseDocs) {
    $path = Join-Path $baseDir $doc
    $content = Get-DocContent -Name $doc -Vo3lkrRoot $Vo3lkrRoot
    Write-TextFileWithBackup -Path $path -Content $content -Overwrite:$Overwrite
  }

  # Registry layer: registers + schemas
  # Contract: repo-tracked SSOT is authoritative; bootstrap copies those baseline files into the global SSOT root.
  # Do not write to tracked repo registries during normal runs.
  $registersDirGlobal = Join-Path $Vo3lkrRoot '01_SYSTEM\registers'
  $schemasDirGlobal = Join-Path $Vo3lkrRoot '01_SYSTEM\schemas'
  New-DirectoryIfMissing -Path $registersDirGlobal
  New-DirectoryIfMissing -Path $schemasDirGlobal

  $registersDirRepo = Join-Path $RepoRoot '01_SYSTEM\registers'
  $schemasDirRepo = Join-Path $RepoRoot '01_SYSTEM\schemas'

  foreach ($reg in $FolderSpec.Registers) {
    $csvPathRepo = Join-Path $registersDirRepo ("{0}.csv" -f $reg.Name)
    $schemaPathRepo = Join-Path $schemasDirRepo ("{0}.schema.json" -f $reg.Name)
    if (-not (Test-Path -LiteralPath $csvPathRepo)) {
      throw "Repo SSOT register missing: $csvPathRepo"
    }
    if (-not (Test-Path -LiteralPath $schemaPathRepo)) {
      throw "Repo SSOT schema missing: $schemaPathRepo"
    }

    $csvContent = (Get-Content -LiteralPath $csvPathRepo -Raw -ErrorAction Stop)
    if (-not ($csvContent.Trim())) {
      throw "Repo SSOT register is empty: $csvPathRepo"
    }

    $schemaContent = (Get-Content -LiteralPath $schemaPathRepo -Raw -ErrorAction Stop)
    if (-not ($schemaContent.Trim())) {
      throw "Repo SSOT schema is empty: $schemaPathRepo"
    }

    $csvPathGlobal = Join-Path $registersDirGlobal ("{0}.csv" -f $reg.Name)
    $schemaPathGlobal = Join-Path $schemasDirGlobal ("{0}.schema.json" -f $reg.Name)

    Write-TextFileWithBackup -Path $csvPathGlobal -Content $csvContent -Overwrite:$Overwrite
    Write-TextFileWithBackup -Path $schemaPathGlobal -Content $schemaContent -Overwrite:$Overwrite
  }

  Write-Host "\nBootstrap complete." -ForegroundColor Cyan
  Write-Host "Base docs: $baseDir" -ForegroundColor Cyan
}

function Get-VenvPythonPath {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $venvDir = Join-Path $RepoRoot '.venv'
  if ($IsWindows) {
    return (Join-Path $venvDir 'Scripts\python.exe')
  }
  return (Join-Path $venvDir 'bin/python')
}

function New-RepoVenvIfMissing {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $venvDir = Join-Path $RepoRoot '.venv'
  if (Test-Path -LiteralPath $venvDir) {
    return @{ Created = $false; Command = '(exists)'; ExitCode = 0 }
  }

  Write-Host "[VERIFY] .venv missing; creating venv..." -ForegroundColor Cyan

  $attempts = @()
  if ($IsWindows) {
    $attempts += , @('py', @('-3.12', '-m', 'venv', $venvDir))
    $attempts += , @('py', @('-3', '-m', 'venv', $venvDir))
    $attempts += , @('python', @('-m', 'venv', $venvDir))
  }
  else {
    $attempts += , @('python3', @('-m', 'venv', $venvDir))
    $attempts += , @('python', @('-m', 'venv', $venvDir))
  }

  foreach ($a in $attempts) {
    $exe = $a[0]
    $args = $a[1]
    $cmdDisplay = "$exe $($args -join ' ')"

    try {
      & $exe @args
      if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $venvDir)) {
        return @{ Created = $true; Command = $cmdDisplay; ExitCode = 0 }
      }
    }
    catch {
      # try next
    }
  }

  throw "Failed to create .venv at '$venvDir'. Tried: $($attempts | ForEach-Object { $_[0] + ' ' + (($_[1]) -join ' ') } -join ' | ')"
}

function Invoke-Verify {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$Vo3lkrRoot,
    [Parameter(Mandatory = $true)][string]$InputPath,
    [Parameter(Mandatory = $true)][string]$Out,
    [Parameter(Mandatory = $true)][string]$StatepackOut,
    [Parameter(Mandatory = $true)][string]$StatepackPrefix,
    [switch]$SkipVenv,
    [switch]$SkipDeps,
    [switch]$SkipCompile,
    [switch]$SkipTests,
    [switch]$Smoke,
    [switch]$SkipAudit,
    [switch]$SkipStatepack,
    [switch]$CI,
    [string]$StrictGate
  )

  $strictGateBool = $null
  if (-not [string]::IsNullOrWhiteSpace($StrictGate)) {
    if ($StrictGate -match '^(true|1)$') { $strictGateBool = $true }
    elseif ($StrictGate -match '^(false|0)$') { $strictGateBool = $false }
  }

  $steps = @(
    @{ Name = 'Ensure .venv'; Skip = [bool]$SkipVenv },
    @{ Name = 'Install deps (requirements.txt)'; Skip = [bool]$SkipDeps },
    @{ Name = 'Compile src (compileall)'; Skip = [bool]$SkipCompile },
    @{ Name = 'Run tests (tests/run.py --mode all)'; Skip = [bool]$SkipTests },
    @{ Name = 'Quality gate (tools/quality_gate.py)'; Skip = $false },
    @{ Name = 'Patches size guard (patches/ <= limit)'; Skip = $false },
    @{ Name = 'Governance audit (vo3lkr.ps1 audit)'; Skip = [bool]$SkipAudit },
    @{ Name = 'Build statepack (git archive)'; Skip = [bool]$SkipStatepack },
    @{ Name = 'Evaluation metrics (eval/evaluation.py)'; Skip = $false },
    @{ Name = 'Automations manager gate'; Skip = $false }
  )

  $startedAt = Get-Date
  $results = New-Object System.Collections.Generic.List[object]
  $failure = $null
  $qualityGateStrict = $false
  $qualityGateExit = $null
  $qualityGateStatus = $null
  $automationsGateStrict = $null
  $automationsGateExit = $null
  $automationsGateStatus = $null
  $automationsGatePass = $null
  $automationsGateReasons = @()
  $automationsGateSeconds = $null
  $automationsGateMode = $null
  $automationsGateMaxStale = $null
  $automationsGateSourceStatusFile = $null

  $inputAbs = if ([System.IO.Path]::IsPathRooted($InputPath)) {
    [System.IO.Path]::GetFullPath($InputPath)
  }
  else {
    [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $InputPath))
  }

  $outDirAbs = if ([System.IO.Path]::IsPathRooted($Out)) {
    [System.IO.Path]::GetFullPath($Out)
  }
  else {
    [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $Out))
  }

  $statepackOutRel = $StatepackOut
  $statepackOutAbs = $null
  if ([System.IO.Path]::IsPathRooted($StatepackOut)) {
    $candidate = [System.IO.Path]::GetFullPath($StatepackOut)
    $repoRootFull = [System.IO.Path]::GetFullPath($RepoRoot)
    if ($candidate.StartsWith($repoRootFull, [System.StringComparison]::OrdinalIgnoreCase)) {
      $statepackOutRel = $candidate.Substring($repoRootFull.Length).TrimStart('\', '/')
      $statepackOutAbs = $candidate
    }
    else {
      throw "StatepackOut must be a path inside the repo root (relative preferred). Given: $StatepackOut"
    }
  }
  else {
    $statepackOutAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $StatepackOut))
  }

  New-DirectoryIfMissing -Path $outDirAbs
  $summaryPath = Join-Path $outDirAbs 'VERIFY_SUMMARY.json'

  $venvPythonResolved = [System.IO.Path]::GetFullPath((Get-VenvPythonPath -RepoRoot $RepoRoot))

  function Add-StepResult {
    param(
      [Parameter(Mandatory = $true)][string]$Name,
      [Parameter(Mandatory = $true)][string]$Status,
      [Parameter(Mandatory = $true)][double]$Seconds,
      [string]$Command,
      [int]$ExitCode = 0,
      [string]$Message
    )
    $results.Add([pscustomobject]@{
        name      = $Name
        status    = $Status
        seconds   = [Math]::Round($Seconds, 3)
        command   = $Command
        exit_code = $ExitCode
        message   = $Message
      }) | Out-Null
  }

  function Write-EvalCompactFeedback {
    param(
      [Parameter(Mandatory = $true)][psobject]$SummaryData,
      [Parameter(Mandatory = $true)][int]$EvalExitCode
    )

    $overallPct = $null
    if ($null -ne $SummaryData.overall_pass_rate_percent) {
      $overallPct = [double]$SummaryData.overall_pass_rate_percent
    }
    elseif ($null -ne $SummaryData.overall_pass_rate) {
      $overallPct = [Math]::Round(([double]$SummaryData.overall_pass_rate) * 100, 1)
    }

    $corePct = $null
    if ($null -ne $SummaryData.core_overall_pass_rate) {
      $corePct = [Math]::Round(([double]$SummaryData.core_overall_pass_rate) * 100, 1)
    }

    $govPct = $null
    if ($null -ne $SummaryData.governance_overall_pass_rate) {
      $govPct = [Math]::Round(([double]$SummaryData.governance_overall_pass_rate) * 100, 1)
    }

    $semanticMode = if ($SummaryData.semantic_mode) { [string]$SummaryData.semantic_mode } else { 'unknown' }
    $datasetType = if ($SummaryData.dataset_type) { [string]$SummaryData.dataset_type } else { 'unknown' }
    $totalEvaluated = if ($null -ne $SummaryData.total_evaluated) { [int]$SummaryData.total_evaluated } else { 0 }

    $headline = "[EVAL] exit={0} mode={1} dataset={2} total={3}" -f $EvalExitCode, $semanticMode, $datasetType, $totalEvaluated
    if ($null -ne $overallPct) { $headline += (" overall={0}%" -f $overallPct) }
    if ($null -ne $corePct) { $headline += (" core={0}%" -f $corePct) }
    if ($null -ne $govPct) { $headline += (" governance={0}%" -f $govPct) }
    Write-Host $headline -ForegroundColor Cyan

    $metricOrder = @('step_accuracy', 'data_integrity', 'completion_rate', 'semantic_quality')
    foreach ($metricName in $metricOrder) {
      $m = $SummaryData.metrics.$metricName
      if ($null -eq $m) { continue }

      $p = [int]($m.pass ?? 0)
      $pa = [int]($m.partial ?? 0)
      $f = [int]($m.fail ?? 0)
      $s = [int]($m.skipped ?? 0)
      $n = if ($null -ne $m.counted) { [int]$m.counted } else { ($p + $pa + $f) }
      $line = "[EVAL] {0}: p={1} pa={2} f={3} s={4} n={5}" -f $metricName, $p, $pa, $f, $s, $n
      $color = if ($f -gt 0) { 'Yellow' } elseif ($pa -gt 0) { 'DarkYellow' } else { 'DarkCyan' }
      Write-Host $line -ForegroundColor $color
    }

    if ($null -ne $overallPct -and $overallPct -lt 30) {
      Write-Host "[WARN] Pass-rate below 30% threshold. Review evaluation results." -ForegroundColor Yellow
    }
  }

  function Run-Step {
    param(
      [Parameter(Mandatory = $true)][int]$Index,
      [Parameter(Mandatory = $true)][int]$Total,
      [Parameter(Mandatory = $true)][string]$Name,
      [Parameter(Mandatory = $true)][bool]$Skip,
      [Parameter(Mandatory = $true)][string]$CommandDisplay,
      [Parameter(Mandatory = $true)][scriptblock]$Action
    )

    $label = "Step $Index/$Total"
    if ($Skip) {
      Write-Host "[VERIFY] ${label}: $Name (SKIP)" -ForegroundColor Yellow
      Add-StepResult -Name $Name -Status 'skipped' -Seconds 0 -Command $CommandDisplay -ExitCode 0
      return
    }

    Write-Host "[VERIFY] ${label}: $Name" -ForegroundColor Cyan
    $sw = [System.Diagnostics.Stopwatch]::StartNew()

    try {
      $global:LASTEXITCODE = 0
      & $Action
      $sw.Stop()

      $exitCode = if ($LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
      if ($exitCode -ne 0) {
        throw "Non-zero exit code: $exitCode"
      }

      Write-Host ("[OK] {0} ({1:N2}s)" -f $Name, $sw.Elapsed.TotalSeconds) -ForegroundColor Green
      Add-StepResult -Name $Name -Status 'ok' -Seconds $sw.Elapsed.TotalSeconds -Command $CommandDisplay -ExitCode 0
    }
    catch {
      $sw.Stop()
      $exitCode = if ($LASTEXITCODE) { [int]$LASTEXITCODE } else { 1 }
      $msg = $_.Exception.Message

      Write-Host "[FAIL] $Name" -ForegroundColor Red
      Write-Host "       Command: $CommandDisplay" -ForegroundColor Red
      Write-Host "       ExitCode: $exitCode" -ForegroundColor Red
      Write-Host "       Error: $msg" -ForegroundColor Red

      Add-StepResult -Name $Name -Status 'fail' -Seconds $sw.Elapsed.TotalSeconds -Command $CommandDisplay -ExitCode $exitCode -Message $msg
      throw
    }
  }

  $total = $steps.Count

  try {
    # Step 1: venv
    $step1Cmd = "(create venv if missing at $([System.IO.Path]::GetFullPath((Join-Path $RepoRoot '.venv'))))"
    Run-Step -Index 1 -Total $total -Name $steps[0].Name -Skip $steps[0].Skip -CommandDisplay $step1Cmd -Action {
      $null = New-RepoVenvIfMissing -RepoRoot $RepoRoot
    }

    if (-not (Test-Path -LiteralPath $venvPythonResolved)) {
      throw "Venv python not found at '$venvPythonResolved'. Cannot continue verify pipeline."
    }

    # Step 2: deps
    $reqPath = Join-Path $RepoRoot 'requirements.txt'
    $step2Cmd = "`"$venvPythonResolved`" -m pip install -r `"$reqPath`""
    Run-Step -Index 2 -Total $total -Name $steps[1].Name -Skip $steps[1].Skip -CommandDisplay $step2Cmd -Action {
      if (-not (Test-Path -LiteralPath $reqPath)) {
        throw "requirements.txt not found: $reqPath"
      }
      & $venvPythonResolved -m pip install -r $reqPath
    }

    # Step 3: compile
    $srcDir = Join-Path $RepoRoot 'src'
    $step3Cmd = "`"$venvPythonResolved`" -m compileall `"$srcDir`""
    Run-Step -Index 3 -Total $total -Name $steps[2].Name -Skip $steps[2].Skip -CommandDisplay $step3Cmd -Action {
      & $venvPythonResolved -m compileall $srcDir
    }

    # Step 4: tests
    $testsRunner = Join-Path $RepoRoot 'tests\run.py'
    $step4Cmd = "`"$venvPythonResolved`" -u `"$testsRunner`" --mode all --input `"$inputAbs`" --out `"$outDirAbs`""
    Run-Step -Index 4 -Total $total -Name $steps[3].Name -Skip $steps[3].Skip -CommandDisplay $step4Cmd -Action {
      & $venvPythonResolved -u $testsRunner --mode all --input $inputAbs --out $outDirAbs

      if ($Smoke) {
        $smokeScript = Join-Path $RepoRoot 'tools\smoke_tagging.ps1'
        if (-not (Test-Path -LiteralPath $smokeScript)) {
          Write-Warning "Smoke script not found (skipping): $smokeScript"
        }
        else {
          & pwsh -NoProfile -ExecutionPolicy Bypass -File $smokeScript
        }
      }
    }

    # Step 5: quality gate
    if ($strictGateBool -eq $false) {
      $qualityGateStrict = $false
    }
    elseif ($strictGateBool -eq $true -or $CI) {
      $qualityGateStrict = $true
    }
    else {
      $qualityGateStrict = $false
    }
    $gateScript = Join-Path $RepoRoot 'tools\quality_gate.py'
    $gateArgs = @($gateScript, '--out', $outDirAbs)
    if ($qualityGateStrict) { $gateArgs += '--strict' }
    $step5Cmd = "`"$venvPythonResolved`" -u `"$gateScript`" --out `"$outDirAbs`"" + $(if ($qualityGateStrict) { " --strict" } else { "" })
    Run-Step -Index 5 -Total $total -Name $steps[4].Name -Skip $steps[4].Skip -CommandDisplay $step5Cmd -Action {
      if (-not (Test-Path -LiteralPath $gateScript)) {
        throw "Quality gate script not found: $gateScript"
      }
      $env:PYTHONUTF8 = "1"
      [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
      $OutputEncoding = [System.Text.Encoding]::UTF8
      & $venvPythonResolved -u @gateArgs
      $qualityGateExit = if ($LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
    }

    # Step 6: patches size guard
    $step6Cmd = 'patches size guard (VO3LK3R_PATCH_MAX_MB or default 25MB)'
    Run-Step -Index 6 -Total $total -Name $steps[5].Name -Skip $steps[5].Skip -CommandDisplay $step6Cmd -Action {
      Assert-PatchesSizeGuard -RepoRoot $RepoRoot
    }

    # Step 7: audit
    $step7Cmd = 'pwsh ./vo3lkr.ps1 audit'
    Run-Step -Index 7 -Total $total -Name $steps[6].Name -Skip $steps[6].Skip -CommandDisplay $step7Cmd -Action {
      Invoke-Audit -Vo3lkrRoot $Vo3lkrRoot -RepoRoot $RepoRoot -Out $outDirAbs
    }

    # Step 8: statepack
    $makeZipScript = Join-Path $RepoRoot 'tools\make_repo_root_zip.ps1'
    $step8Cmd = "pwsh ./tools/make_repo_root_zip.ps1 -OutDir $statepackOutRel -Prefix $StatepackPrefix"
    Run-Step -Index 8 -Total $total -Name $steps[7].Name -Skip $steps[7].Skip -CommandDisplay $step8Cmd -Action {
      if (-not (Test-Path -LiteralPath $makeZipScript)) {
        throw "Statepack script not found: $makeZipScript"
      }
      New-DirectoryIfMissing -Path $statepackOutAbs
      & pwsh -NoProfile -ExecutionPolicy Bypass -File $makeZipScript -OutDir $statepackOutRel -Prefix $StatepackPrefix
    }

    # Step 9: evaluation metrics
    $evalScript = Join-Path $RepoRoot 'eval\evaluation.py'
    $evalResults = Join-Path $outDirAbs 'evaluation_results.json'
    $evalSummary = Join-Path $outDirAbs 'evaluation_summary.json'
    $step9Cmd = "`"$venvPythonResolved`" `"$evalScript`" --output `"$outDirAbs`""
    Run-Step -Index 9 -Total $total -Name $steps[8].Name -Skip $steps[8].Skip -CommandDisplay $step9Cmd -Action {
      if (-not (Test-Path -LiteralPath $evalScript)) {
        Write-Host "[WARN] Evaluation script not found (non-critical): $evalScript" -ForegroundColor Yellow
        Add-StepResult -Name $steps[8].Name -Status 'skipped' -Seconds 0 -Command $step9Cmd -ExitCode 0 -Message "Evaluation script not found"
        return
      }

      $env:PYTHONUTF8 = "1"
      [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
      $OutputEncoding = [System.Text.Encoding]::UTF8

      & $venvPythonResolved -u $evalScript --output $outDirAbs 2>&1 | Tee-Object -Variable evalOutput | Out-Null

      $evalExit = if ($LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
      if ($evalExit -ne 0) {
        Write-Host "[WARN] Evaluation failed with exit code $evalExit (non-critical)" -ForegroundColor Yellow
        # Don't throw; evaluation failure doesn't block verify
        $global:LASTEXITCODE = 0
      }

      # Extract compact realtime metrics from summary if available
      if (Test-Path -LiteralPath $evalSummary) {
        try {
          $summaryData = Get-Content -LiteralPath $evalSummary -Raw | ConvertFrom-Json
          Write-EvalCompactFeedback -SummaryData $summaryData -EvalExitCode $evalExit
        }
        catch {
          # Silently ignore parse errors
        }
      }
    }

    # Step 10: automations manager gate (non-blocking by default; strict in CI/StrictGate=true)
    $gateStrict = $false
    if ($strictGateBool -eq $true -or $CI) {
      $gateStrict = $true
    }
    $automationsGateStrict = $gateStrict
    $gateModeLabel = if ($gateStrict) { 'strict' } else { 'non-blocking' }
    $step10Name = "{0} ({1})" -f $steps[9].Name, $gateModeLabel
    $step10Cmd = "pwsh ./vo3lkr.ps1 automations-manager:snapshot ($gateModeLabel)"
    Run-Step -Index 10 -Total $total -Name $step10Name -Skip $steps[9].Skip -CommandDisplay $step10Cmd -Action {
      & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot 'vo3lkr.ps1') 'automations-manager:snapshot'
      $gateExit = if ($LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }

      $gateSummaryPath = Join-Path $RepoRoot 'output\AUTOMATIONS_MANAGER_GATE.json'
      if (Test-Path -LiteralPath $gateSummaryPath) {
        try {
          $gateSummary = Get-Content -LiteralPath $gateSummaryPath -Raw | ConvertFrom-Json
          $automationsGatePass = $gateSummary.pass
          $automationsGateReasons = @($gateSummary.reasons)
          $automationsGateSeconds = $gateSummary.seconds_since_last_run
          $automationsGateMode = $gateSummary.mode
        }
        catch {
          # keep gate summary fields nullable if parsing fails
        }
      }

      if ($gateExit -ne 0) {
        if ($gateStrict) {
          throw "Automations manager snapshot/gate failed with exit code $gateExit (strict mode)"
        }
        else {
          Write-Host "[WARN] Automations manager snapshot/gate failed with exit code $gateExit (non-critical)" -ForegroundColor Yellow
          $global:LASTEXITCODE = 0
        }
      }
    }
  }
  catch {
    $failure = $_
  }
  finally {
    $pythonExe = $venvPythonResolved
    try {
      if (Test-Path -LiteralPath $venvPythonResolved) {
        $pythonExe = (& $venvPythonResolved -c "import sys; print(sys.executable)") -join "`n"
        $pythonExe = $pythonExe.Trim()
      }
    }
    catch {
      $pythonExe = $venvPythonResolved
    }

    $finishedAt = Get-Date
    $overall = if ($failure) { 'fail' } else { 'ok' }

    $failureMessage = $null
    if ($failure) {
      try { $failureMessage = $failure.Exception.Message } catch { $failureMessage = "$failure" }
    }

    $stepsOut = @()
    try { $stepsOut = $results.ToArray() } catch { $stepsOut = @($results) }
    $qualityGateStep = $stepsOut | Where-Object { $_.name -eq 'Quality gate (tools/quality_gate.py)' } | Select-Object -First 1
    if ($qualityGateStep) {
      $qualityGateStatus = $qualityGateStep.status
      if ($null -eq $qualityGateExit) { $qualityGateExit = $qualityGateStep.exit_code }
    }
    $automationsGateStep = $stepsOut | Where-Object { $_.name -like 'Automations manager gate*' } | Select-Object -First 1
    if ($automationsGateStep) {
      $automationsGateStatus = $automationsGateStep.status
      if ($null -eq $automationsGateExit) { $automationsGateExit = $automationsGateStep.exit_code }
    }
    $gateSummaryPathFinal = Join-Path $RepoRoot 'output\AUTOMATIONS_MANAGER_GATE.json'
    if (Test-Path -LiteralPath $gateSummaryPathFinal) {
      try {
        $gateSummaryFinal = Get-Content -LiteralPath $gateSummaryPathFinal -Raw | ConvertFrom-Json
        $automationsGatePass = $gateSummaryFinal.pass
        $automationsGateReasons = @($gateSummaryFinal.reasons)
        $automationsGateSeconds = $gateSummaryFinal.seconds_since_last_run
        $automationsGateMode = $gateSummaryFinal.mode
        $automationsGateMaxStale = $gateSummaryFinal.max_stale_seconds
        $automationsGateSourceStatusFile = $gateSummaryFinal.source_status_file
      }
      catch {
        # keep nullable on parse failure
      }
    }

    $summary = [pscustomobject]@{
      verify_version = 1
      status         = $overall
      started_at     = $startedAt.ToString('o')
      finished_at    = $finishedAt.ToString('o')
      total_seconds  = [Math]::Round(($finishedAt - $startedAt).TotalSeconds, 3)
      repo_root      = $RepoRoot
      vo3lkr_root    = $Vo3lkrRoot
      venv_python    = $venvPythonResolved
      sys_executable = $pythonExe
      input          = $inputAbs
      out_dir        = $outDirAbs
      statepack_out  = $statepackOutAbs
      statepack_pref = $StatepackPrefix
      ci             = [bool]$CI
      quality_gate   = [pscustomobject]@{
        strict    = [bool]$qualityGateStrict
        exit_code = $qualityGateExit
        status    = $qualityGateStatus
      }
      automations_gate = [pscustomobject]@{
        strict                 = [bool]$automationsGateStrict
        exit_code              = $automationsGateExit
        status                 = $automationsGateStatus
        pass                   = $automationsGatePass
        reasons                = $automationsGateReasons
        max_stale_seconds      = $automationsGateMaxStale
        seconds_since_last_run = $automationsGateSeconds
        mode                   = $automationsGateMode
        source_status_file     = $automationsGateSourceStatusFile
      }
      steps          = $stepsOut
      failure        = $failureMessage
    }

    $summaryJson = $summary | ConvertTo-Json -Depth 20
    Set-Content -LiteralPath $summaryPath -Value $summaryJson -Encoding utf8

    Write-Host "`n[VERIFY] Summary written: $summaryPath" -ForegroundColor Cyan
    if (-not $failure) {
      Write-Host "[VERIFY] DONE" -ForegroundColor Green
    }
  }

  if ($failure) {
    throw $failure
  }
}

function Invoke-AutomationsManagerOnce {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $managerRoot = Join-Path $RepoRoot 'tools/ai_automations_manager'
  if (-not (Test-Path -LiteralPath $managerRoot)) {
    throw "Automations manager not found: $managerRoot"
  }

  $venvPython = Get-VenvPythonPath -RepoRoot $RepoRoot
  if (-not (Test-Path -LiteralPath $venvPython)) {
    throw "Repo-local venv python not found at '$venvPython'. Run: pwsh ./vo3lkr.ps1 verify (or bootstrap)"
  }

  $configPath = Join-Path $managerRoot 'config/automations.yaml'
  if (-not (Test-Path -LiteralPath $configPath)) {
    throw "Automations manager config not found: $configPath"
  }

  Write-Host "[RUN] Automations Manager (once)" -ForegroundColor Cyan
  Write-Host "      root:   $managerRoot" -ForegroundColor DarkGray
  Write-Host "      config: $configPath" -ForegroundColor DarkGray

  Push-Location $managerRoot
  try {
    & $venvPython '-m' 'src.automation_manager.main' '--once' '--config' 'config/automations.yaml'
    if ($LASTEXITCODE -ne 0) {
      throw "Automations manager returned exit code $LASTEXITCODE"
    }
  }
  finally {
    Pop-Location
  }

  Write-Host "[OK] Automations Manager one-shot completed." -ForegroundColor Green
}

function Invoke-AutomationsManagerInstall {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [switch]$EnableActiveRun
  )

  $installer = Join-Path $RepoRoot 'tools/ai_automations_manager/scripts/install_schtask.ps1'
  if (-not (Test-Path -LiteralPath $installer)) {
    throw "Install script not found: $installer"
  }

  Write-Host "[RUN] Install Automations Manager scheduled task" -ForegroundColor Cyan
  $args = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $installer)
  if ($EnableActiveRun) {
    $args += '-EnableActiveRun'
  }
  & pwsh @args
  if ($LASTEXITCODE -ne 0) {
    throw "Install script exited with code $LASTEXITCODE"
  }
}

function Invoke-AutomationsManagerStatus {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $taskName = 'Vo3lk3r AI Automations Manager (Pilot)'
  $logPath = Join-Path $RepoRoot 'tools/ai_automations_manager/logs/manager.log'

  Write-Host "=== Automations Manager Status ===" -ForegroundColor Cyan
  Write-Host "Task: $taskName" -ForegroundColor Cyan

  try {
    $task = Get-ScheduledTask -TaskName $taskName -ErrorAction Stop
    $taskInfo = Get-ScheduledTaskInfo -TaskName $taskName -ErrorAction Stop
    $action = $task.Actions | Select-Object -First 1

    Write-Host ("State:        {0}" -f $task.State) -ForegroundColor Cyan
    Write-Host ("LastRunTime:  {0}" -f $taskInfo.LastRunTime) -ForegroundColor Cyan
    Write-Host ("LastResult:   {0}" -f $taskInfo.LastTaskResult) -ForegroundColor Cyan
    Write-Host ("NextRunTime:  {0}" -f $taskInfo.NextRunTime) -ForegroundColor Cyan
    if ($action) {
      Write-Host ("Execute:      {0}" -f $action.Execute) -ForegroundColor DarkGray
      Write-Host ("Arguments:    {0}" -f $action.Arguments) -ForegroundColor DarkGray
      if ($action.WorkingDirectory) {
        Write-Host ("WorkingDir:   {0}" -f $action.WorkingDirectory) -ForegroundColor DarkGray
      }
    }

  }
  catch {
    Write-Host ("State:        limited ({0})" -f $_.Exception.Message) -ForegroundColor Yellow
    try {
      $raw = & schtasks /Query /TN $taskName /V /FO LIST 2>$null
      if ($LASTEXITCODE -eq 0 -and $raw) {
        $interesting = $raw | Where-Object {
          $_ -match '^(Status|Letzte Laufzeit|Letztes Ergebnis|Nächste Laufzeit|Auszuführende Aufgabe|Starten in):'
        }
        foreach ($line in $interesting) { Write-Host $line -ForegroundColor DarkGray }
      }
    }
    catch {
      # no-op; logs section below still gives useful signal
    }
  }

  Write-Host ""
  Write-Host "Recent Logs:" -ForegroundColor Cyan
  if (Test-Path -LiteralPath $logPath) {
    Get-Content -LiteralPath $logPath | Select-Object -Last 20 | ForEach-Object { Write-Host $_ }
  }
  else {
    Write-Host "  (no manager.log yet)" -ForegroundColor DarkGray
  }
}

function Invoke-AutomationsManagerStatusAdmin {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $taskName = 'Vo3lk3r AI Automations Manager (Pilot)'
  $logPath = Join-Path $RepoRoot 'tools/ai_automations_manager/logs/manager.log'

  Write-Host "=== Automations Manager Status (schtasks) ===" -ForegroundColor Cyan
  Write-Host "Task: $taskName" -ForegroundColor Cyan

  try {
    $taskObj = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    if ($taskObj) {
      Write-Host ("Enabled:      {0}" -f $taskObj.Settings.Enabled) -ForegroundColor DarkGray
      Write-Host ("State:        {0}" -f $taskObj.State) -ForegroundColor DarkGray
      $action0 = $taskObj.Actions | Select-Object -First 1
      if ($action0 -and $action0.Arguments) {
        $mode = if ($action0.Arguments -match '(?i)\s-AutopilotOff(\s|$)') { 'SAFE' } else { 'ACTIVE' }
        Write-Host ("Mode:         {0}" -f $mode) -ForegroundColor DarkGray
      }
    }
    else {
      Write-Host "Task:         not installed" -ForegroundColor Yellow
      $raw = $null
    }

    if ($taskObj) {
      $raw = & schtasks /Query /TN $taskName /V /FO LIST 2>$null
    }
    if ($LASTEXITCODE -ne 0) {
      throw "schtasks returned exit code $LASTEXITCODE"
    }
    if ($raw) {
      $interesting = $raw | Where-Object {
        $_ -match '^(Status|Letzte Laufzeit|Letztes Ergebnis|Nächste Laufzeit|Auszuführende Aufgabe|Starten in):'
      }
      foreach ($line in $interesting) { Write-Host $line -ForegroundColor DarkGray }
    }
  }
  catch {
    Write-Host ("Task query failed: {0}" -f $_.Exception.Message) -ForegroundColor Yellow
  }

  Write-Host ""
  Write-Host "Recent Logs:" -ForegroundColor Cyan
  if (Test-Path -LiteralPath $logPath) {
    Get-Content -LiteralPath $logPath | Select-Object -Last 20 | ForEach-Object { Write-Host $_ }
  }
  else {
    Write-Host "  (no manager.log yet)" -ForegroundColor DarkGray
  }
}

function Invoke-AutomationsManagerRunNow {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $taskName = 'Vo3lk3r AI Automations Manager (Pilot)'
  $before = $null
  try { $before = Get-ScheduledTaskInfo -TaskName $taskName -ErrorAction Stop } catch { $before = $null }

  Write-Host "[RUN] Trigger scheduled task now: $taskName" -ForegroundColor Cyan
  & schtasks /Run /TN $taskName
  if ($LASTEXITCODE -ne 0) {
    throw "schtasks /Run failed with exit code $LASTEXITCODE"
  }

  Start-Sleep -Seconds 2
  $after = $null
  try { $after = Get-ScheduledTaskInfo -TaskName $taskName -ErrorAction Stop } catch { $after = $null }

  $schedulerRan = $false
  if ($after) {
    if ($before) {
      $schedulerRan = ($after.LastRunTime -gt $before.LastRunTime)
    }
    else {
      $schedulerRan = ($after.LastRunTime.Year -gt 2000)
    }
  }

  if (-not $schedulerRan) {
    Write-Host "[WARN] Scheduler trigger did not advance LastRunTime; using direct fallback run." -ForegroundColor Yellow
    Invoke-AutomationsManagerOnce -RepoRoot $RepoRoot
  }
}

function Invoke-AutomationsManagerPause {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $taskName = 'Vo3lk3r AI Automations Manager (Pilot)'
  Write-Host "[RUN] Pause scheduled task: $taskName" -ForegroundColor Cyan
  try {
    Disable-ScheduledTask -TaskName $taskName -ErrorAction Stop | Out-Null
  }
  catch {
    & schtasks /Change /TN $taskName /DISABLE | Out-Null
    if ($LASTEXITCODE -ne 0) {
      throw "Failed to disable scheduled task '$taskName' (exit $LASTEXITCODE)"
    }
  }
  Write-Host "[OK] Task paused." -ForegroundColor Green
}

function Invoke-AutomationsManagerResume {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $taskName = 'Vo3lk3r AI Automations Manager (Pilot)'
  Write-Host "[RUN] Resume scheduled task: $taskName" -ForegroundColor Cyan
  try {
    Enable-ScheduledTask -TaskName $taskName -ErrorAction Stop | Out-Null
  }
  catch {
    & schtasks /Change /TN $taskName /ENABLE | Out-Null
    if ($LASTEXITCODE -ne 0) {
      throw "Failed to enable scheduled task '$taskName' (exit $LASTEXITCODE)"
    }
  }
  Write-Host "[OK] Task resumed." -ForegroundColor Green
}

function Invoke-AutomationsManagerBrokerStart {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $startScript = Join-Path $RepoRoot 'tools/automation_starter_broker/scripts/start_broker_bg.ps1'
  $statusScript = Join-Path $RepoRoot 'tools/automation_starter_broker/scripts/status_broker.ps1'
  $stderrLog = Join-Path $RepoRoot 'tools/automation_starter_broker/runtime/broker.stderr.log'

  if (-not (Test-Path -LiteralPath $startScript)) {
    throw "Broker start script not found: $startScript"
  }
  if (-not (Test-Path -LiteralPath $statusScript)) {
    throw "Broker status script not found: $statusScript"
  }

  Write-Host "[RUN] Broker start (background)" -ForegroundColor Cyan

  $attempt = 0
  while ($attempt -lt 2) {
    $attempt += 1
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $startScript
    if ($LASTEXITCODE -ne 0) {
      throw "Broker start script exited with code $LASTEXITCODE"
    }

    Start-Sleep -Milliseconds 900
    $statusRaw = & pwsh -NoProfile -ExecutionPolicy Bypass -File $statusScript
    if ($LASTEXITCODE -eq 0 -and $statusRaw) {
      try {
        $status = (($statusRaw -join "`n") | ConvertFrom-Json)
        if ($status.pid_running -and $status.health_ok) {
          Write-Host "[OK] Broker start verified." -ForegroundColor Green
          return
        }
      }
      catch {
        # continue to retry / fail with diagnostics
      }
    }

    if ($attempt -lt 2) {
      Write-Host "[WARN] Broker not healthy after start attempt; retrying once..." -ForegroundColor Yellow
      Start-Sleep -Milliseconds 900
    }
  }

  $logTail = ''
  if (Test-Path -LiteralPath $stderrLog) {
    $logTail = (Get-Content -LiteralPath $stderrLog | Select-Object -Last 20) -join "`n"
  }
  throw "Broker start verification failed after retry. stderr tail:`n$logTail"
}

function Invoke-AutomationsManagerBrokerStop {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $scriptPath = Join-Path $RepoRoot 'tools/automation_starter_broker/scripts/stop_broker.ps1'
  if (-not (Test-Path -LiteralPath $scriptPath)) {
    throw "Broker stop script not found: $scriptPath"
  }
  Write-Host "[RUN] Broker stop" -ForegroundColor Cyan
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath
  if ($LASTEXITCODE -ne 0) {
    throw "Broker stop script exited with code $LASTEXITCODE"
  }
}

function Invoke-AutomationsManagerBrokerStatus {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $scriptPath = Join-Path $RepoRoot 'tools/automation_starter_broker/scripts/status_broker.ps1'
  if (-not (Test-Path -LiteralPath $scriptPath)) {
    throw "Broker status script not found: $scriptPath"
  }
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath
  if ($LASTEXITCODE -ne 0) {
    throw "Broker status script exited with code $LASTEXITCODE"
  }
}

function Invoke-AutomationsManagerBrokerStatusJson {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $scriptPath = Join-Path $RepoRoot 'tools/automation_starter_broker/scripts/status_broker.ps1'
  $outDir = Join-Path $RepoRoot 'output'
  New-DirectoryIfMissing -Path $outDir
  $outPath = Join-Path $outDir 'AUTOMATIONS_MANAGER_BROKER_STATUS.json'

  $payload = [ordered]@{
    timestamp = (Get-Date).ToString('o')
    repo_root = $RepoRoot
    script_exists = (Test-Path -LiteralPath $scriptPath)
    ok = $false
    broker = $null
    error = $null
  }

  if ($payload.script_exists) {
    try {
      $lines = & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath
      if ($LASTEXITCODE -eq 0 -and $lines) {
        $raw = ($lines -join "`n")
        try {
          $payload.broker = ($raw | ConvertFrom-Json)
          $payload.ok = $true
        }
        catch {
          $payload.error = "Broker status output was not valid JSON"
        }
      }
      else {
        $payload.error = "Broker status script failed with exit code $LASTEXITCODE"
      }
    }
    catch {
      $payload.error = $_.Exception.Message
    }
  }
  else {
    $payload.error = "Broker status script not found: $scriptPath"
  }

  $json = $payload | ConvertTo-Json -Depth 10
  Set-Content -LiteralPath $outPath -Value $json -Encoding utf8
  Write-Output $json
}

function Invoke-AutomationsManagerBrokerStatusPrometheus {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $jsonRaw = Invoke-AutomationsManagerBrokerStatusJson -RepoRoot $RepoRoot
  $status = $jsonRaw | ConvertFrom-Json
  $outDir = Join-Path $RepoRoot 'output'
  New-DirectoryIfMissing -Path $outDir
  $outPath = Join-Path $outDir 'AUTOMATIONS_MANAGER_BROKER_STATUS.prom'

  $scriptExists = if ($status.script_exists) { 1 } else { 0 }
  $ok = if ($status.ok) { 1 } else { 0 }
  $pidFileExists = if ($status.broker -and $status.broker.pid_file_exists) { 1 } else { 0 }
  $pidRunning = if ($status.broker -and $status.broker.pid_running) { 1 } else { 0 }
  $healthOk = if ($status.broker -and $status.broker.health_ok) { 1 } else { 0 }
  $observedLive = if ($status.broker -and $status.broker.observed_live) { 1 } else { 0 }
  $managedLive = if ($status.broker -and $status.broker.managed_live) { 1 } else { 0 }
  $consistent = if ($status.broker -and $status.broker.consistent) { 1 } else { 0 }

  $lines = @(
    '# HELP vo3lkr_automations_broker_script_exists Whether broker status script exists.',
    '# TYPE vo3lkr_automations_broker_script_exists gauge',
    "vo3lkr_automations_broker_script_exists $scriptExists",
    '# HELP vo3lkr_automations_broker_status_ok Whether broker status JSON collection was successful.',
    '# TYPE vo3lkr_automations_broker_status_ok gauge',
    "vo3lkr_automations_broker_status_ok $ok",
    '# HELP vo3lkr_automations_broker_pid_file_exists Whether broker PID file exists.',
    '# TYPE vo3lkr_automations_broker_pid_file_exists gauge',
    "vo3lkr_automations_broker_pid_file_exists $pidFileExists",
    '# HELP vo3lkr_automations_broker_pid_running Whether broker PID is currently running.',
    '# TYPE vo3lkr_automations_broker_pid_running gauge',
    "vo3lkr_automations_broker_pid_running $pidRunning",
    '# HELP vo3lkr_automations_broker_health_ok Whether broker health endpoint reports ok=true.',
    '# TYPE vo3lkr_automations_broker_health_ok gauge',
    "vo3lkr_automations_broker_health_ok $healthOk",
    '# HELP vo3lkr_automations_broker_observed_live Whether broker endpoint is currently reachable and healthy.',
    '# TYPE vo3lkr_automations_broker_observed_live gauge',
    "vo3lkr_automations_broker_observed_live $observedLive",
    '# HELP vo3lkr_automations_broker_managed_live Whether broker is both healthy and tracked by a running managed PID.',
    '# TYPE vo3lkr_automations_broker_managed_live gauge',
    "vo3lkr_automations_broker_managed_live $managedLive",
    '# HELP vo3lkr_automations_broker_consistent Whether broker status is internally consistent.',
    '# TYPE vo3lkr_automations_broker_consistent gauge',
    "vo3lkr_automations_broker_consistent $consistent"
  )

  Set-Content -LiteralPath $outPath -Value ($lines -join "`n") -Encoding utf8
  Write-Output ($lines -join "`n")
}

function Invoke-AutomationsManagerBrokerSmoke {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $scriptPath = Join-Path $RepoRoot 'tools/automation_starter_broker/scripts/smoke_broker.ps1'
  if (-not (Test-Path -LiteralPath $scriptPath)) {
    throw "Broker smoke script not found: $scriptPath"
  }
  Write-Host "[RUN] Broker smoke test" -ForegroundColor Cyan
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $scriptPath
  if ($LASTEXITCODE -ne 0) {
    throw "Broker smoke test failed with exit code $LASTEXITCODE"
  }
}

function Confirm-DangerousOperation {
  param(
    [Parameter(Mandatory = $true)][string]$Message,
    [switch]$Force,
    [switch]$CI
  )

  # Auto-confirm in CI environments (GitHub Actions sets $env:CI; caller may also pass -CI or -Force)
  if ($Force -or $CI -or $env:CI) {
    Write-Host "[AUTO-CONFIRM] $Message" -ForegroundColor Yellow
    return $true
  }

  Write-Host ""
  Write-Host "WARNING: DANGEROUS OPERATION" -ForegroundColor Red
  Write-Host $Message -ForegroundColor Yellow
  Write-Host ""
  $answer = Read-Host "Type 'yes' to confirm, anything else to abort"
  if ($answer -ieq 'yes') {
    return $true
  }

  Write-Host "Aborted." -ForegroundColor Red
  return $false
}

function Invoke-AutomationsManagerUninstall {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [switch]$Force,
    [switch]$CI
  )

  $taskName = 'Vo3lk3r AI Automations Manager (Pilot)'
  Write-Host "[RUN] Uninstall scheduled task: $taskName" -ForegroundColor Cyan

  if (-not (Confirm-DangerousOperation -Message "This will permanently remove the scheduled task '$taskName'." -Force:$Force -CI:$CI)) {
    return
  }

  try {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction Stop
    Write-Host "[OK] Task uninstalled." -ForegroundColor Green
  }
  catch {
    & schtasks /Delete /TN $taskName /F | Out-Null
    if ($LASTEXITCODE -ne 0) {
      throw "Failed to uninstall scheduled task '$taskName' (exit $LASTEXITCODE)"
    }
    Write-Host "[OK] Task uninstalled (schtasks fallback)." -ForegroundColor Green
  }
}

function Invoke-AutomationsManagerUpActive {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  Invoke-AutomationsManagerInstall -RepoRoot $RepoRoot -EnableActiveRun
  Invoke-AutomationsManagerRunNow -RepoRoot $RepoRoot
  Invoke-AutomationsManagerStatusAdmin -RepoRoot $RepoRoot
}

function Invoke-AutomationsManagerUpSafe {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  Invoke-AutomationsManagerInstall -RepoRoot $RepoRoot
  Invoke-AutomationsManagerRunNow -RepoRoot $RepoRoot
  Invoke-AutomationsManagerStatusAdmin -RepoRoot $RepoRoot
}

function Invoke-AutomationsManagerDown {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  Invoke-AutomationsManagerPause -RepoRoot $RepoRoot
  Invoke-AutomationsManagerStatusAdmin -RepoRoot $RepoRoot
}

function Invoke-AutomationsManagerDoctor {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [switch]$NoExit,
    [switch]$Quiet
  )

  $taskName = 'Vo3lk3r AI Automations Manager (Pilot)'
  $managerRoot = Join-Path $RepoRoot 'tools/ai_automations_manager'
  $configPath = Join-Path $managerRoot 'config/automations.yaml'
  $logPath = Join-Path $managerRoot 'logs/manager.log'
  $status = 'ok'

  function Write-AMCheck {
    param([string]$Name, [string]$State, [string]$Message)
    if (-not $Quiet) {
      $color = if ($State -eq 'ok') { 'Green' } elseif ($State -eq 'warn') { 'Yellow' } else { 'Red' }
      Write-Host ("[{0}] {1}: {2}" -f $State.ToUpper(), $Name, $Message) -ForegroundColor $color
    }
    if ($State -eq 'fail') { $script:status = 'fail' }
    elseif ($State -eq 'warn' -and $script:status -ne 'fail') { $script:status = 'warn' }
  }

  if (-not $Quiet) {
    Write-Host "=== Automations Manager Doctor ===" -ForegroundColor Cyan
  }
  Write-AMCheck 'manager_root' $(if (Test-Path -LiteralPath $managerRoot) { 'ok' } else { 'fail' }) $managerRoot
  Write-AMCheck 'config' $(if (Test-Path -LiteralPath $configPath) { 'ok' } else { 'fail' }) $configPath

  try {
    $task = Get-ScheduledTask -TaskName $taskName -ErrorAction Stop
    $info = Get-ScheduledTaskInfo -TaskName $taskName -ErrorAction Stop
    $action = $task.Actions | Select-Object -First 1
    $mode = if ($action -and $action.Arguments -match '(?i)\s-AutopilotOff(\s|$)') { 'SAFE' } else { 'ACTIVE' }
    Write-AMCheck 'task_enabled' $(if ($task.Settings.Enabled) { 'ok' } else { 'warn' }) ("enabled={0}, state={1}" -f $task.Settings.Enabled, $task.State)
    Write-AMCheck 'task_mode' 'ok' $mode
    Write-AMCheck 'task_last_result' $(if ($info.LastTaskResult -eq 0) { 'ok' } else { 'warn' }) ("last_result={0}" -f $info.LastTaskResult)
    if ($info.LastRunTime.Year -gt 2000) {
      $age = (Get-Date) - $info.LastRunTime
      $state = if ($age.TotalMinutes -le 20) { 'ok' } else { 'warn' }
      Write-AMCheck 'task_last_run_age' $state ("{0:N1} min" -f $age.TotalMinutes)
    }
    else {
      Write-AMCheck 'task_last_run_age' 'warn' 'never run'
    }
  }
  catch {
    Write-AMCheck 'task' 'warn' ("not accessible/installed: {0}" -f $_.Exception.Message)
  }

  if (Test-Path -LiteralPath $logPath) {
    $logItem = Get-Item -LiteralPath $logPath
    $age = (Get-Date) - $logItem.LastWriteTime
    $state = if ($age.TotalMinutes -le 30) { 'ok' } else { 'warn' }
    Write-AMCheck 'log_freshness' $state ("{0:N1} min (last write)" -f $age.TotalMinutes)
  }
  else {
    Write-AMCheck 'log_freshness' 'warn' 'manager.log missing'
  }

  if (-not $Quiet) {
    Write-Host ("Doctor status: {0}" -f $status.ToUpper()) -ForegroundColor Cyan
  }
  if ($NoExit) { return $status }
  if ($status -eq 'fail') { exit 2 }
}

function Invoke-AutomationsManagerStatusJson {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $taskName = 'Vo3lk3r AI Automations Manager (Pilot)'
  $managerRoot = Join-Path $RepoRoot 'tools/ai_automations_manager'
  $configPath = Join-Path $managerRoot 'config/automations.yaml'
  $logPath = Join-Path $managerRoot 'logs/manager.log'
  $outDir = Join-Path $RepoRoot 'output'
  New-DirectoryIfMissing -Path $outDir
  $outPath = Join-Path $outDir 'AUTOMATIONS_MANAGER_STATUS.json'

  $taskInstalled = $false
  $enabled = $null
  $state = $null
  $mode = $null
  $lastRun = $null
  $nextRun = $null
  $lastResult = $null

  try {
    $task = Get-ScheduledTask -TaskName $taskName -ErrorAction Stop
    $info = Get-ScheduledTaskInfo -TaskName $taskName -ErrorAction Stop
    $taskInstalled = $true
    $enabled = [bool]$task.Settings.Enabled
    $state = [string]$task.State
    $lastRun = $info.LastRunTime
    $nextRun = $info.NextRunTime
    $lastResult = $info.LastTaskResult
    $action = $task.Actions | Select-Object -First 1
    if ($action -and $action.Arguments) {
      $mode = if ($action.Arguments -match '(?i)\s-AutopilotOff(\s|$)') { 'SAFE' } else { 'ACTIVE' }
    }
  }
  catch {
    $taskInstalled = $false
  }

  $logExists = Test-Path -LiteralPath $logPath
  $logLastWrite = $null
  $logTail = @()
  if ($logExists) {
    $logItem = Get-Item -LiteralPath $logPath
    $logLastWrite = $logItem.LastWriteTime
    $logTail = @(Get-Content -LiteralPath $logPath | Select-Object -Last 10)
  }

  $payload = [pscustomobject]@{
    timestamp       = (Get-Date).ToString('o')
    repo_root       = $RepoRoot
    task_name       = $taskName
    task_installed  = $taskInstalled
    enabled         = $enabled
    state           = $state
    mode            = $mode
    last_run_time   = $(if ($lastRun) { $lastRun.ToString('o') } else { $null })
    next_run_time   = $(if ($nextRun) { $nextRun.ToString('o') } else { $null })
    last_result     = $lastResult
    manager_root    = $managerRoot
    config_exists   = (Test-Path -LiteralPath $configPath)
    log_exists      = $logExists
    log_last_write  = $(if ($logLastWrite) { $logLastWrite.ToString('o') } else { $null })
    log_tail        = $logTail
  }

  $json = $payload | ConvertTo-Json -Depth 10
  Set-Content -LiteralPath $outPath -Value $json -Encoding utf8
  Write-Output $json
}

function Invoke-AutomationsManagerStatusPrometheus {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $jsonRaw = Invoke-AutomationsManagerStatusJson -RepoRoot $RepoRoot
  $status = $jsonRaw | ConvertFrom-Json
  $outDir = Join-Path $RepoRoot 'output'
  New-DirectoryIfMissing -Path $outDir
  $outPath = Join-Path $outDir 'AUTOMATIONS_MANAGER_STATUS.prom'

  $installed = if ($status.task_installed) { 1 } else { 0 }
  $enabled = if ($status.enabled) { 1 } else { 0 }
  $ready = if ($status.state -eq 'Ready') { 1 } else { 0 }
  $safe = if ($status.mode -eq 'SAFE') { 1 } else { 0 }
  $active = if ($status.mode -eq 'ACTIVE') { 1 } else { 0 }
  $resultOk = if ($status.last_result -eq 0) { 1 } else { 0 }
  $logExists = if ($status.log_exists) { 1 } else { 0 }

  $nowEpoch = [DateTimeOffset]::Now.ToUnixTimeSeconds()
  $lastRunEpoch = 0
  if ($status.last_run_time) {
    $rawLastRun = [string]$status.last_run_time
    try {
      $dt = [DateTimeOffset]::ParseExact($rawLastRun, 'o', [Globalization.CultureInfo]::InvariantCulture)
      $lastRunEpoch = $dt.ToUnixTimeSeconds()
    }
    catch {
      try {
        $tmp = [DateTimeOffset]::MinValue
        if ([DateTimeOffset]::TryParse($rawLastRun, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind, [ref]$tmp)) {
          $lastRunEpoch = $tmp.ToUnixTimeSeconds()
        }
      }
      catch { $lastRunEpoch = 0 }
    }
  }
  $secondsSinceLastRun = if ($lastRunEpoch -gt 0) { [Math]::Max(0, $nowEpoch - $lastRunEpoch) } else { -1 }

  $lines = @(
    '# HELP vo3lkr_automations_manager_task_installed Whether the scheduled task is installed.',
    '# TYPE vo3lkr_automations_manager_task_installed gauge',
    "vo3lkr_automations_manager_task_installed $installed",
    '# HELP vo3lkr_automations_manager_task_enabled Whether the scheduled task is enabled.',
    '# TYPE vo3lkr_automations_manager_task_enabled gauge',
    "vo3lkr_automations_manager_task_enabled $enabled",
    '# HELP vo3lkr_automations_manager_task_ready Whether task scheduler state is Ready.',
    '# TYPE vo3lkr_automations_manager_task_ready gauge',
    "vo3lkr_automations_manager_task_ready $ready",
    '# HELP vo3lkr_automations_manager_mode_safe Whether manager mode is SAFE.',
    '# TYPE vo3lkr_automations_manager_mode_safe gauge',
    "vo3lkr_automations_manager_mode_safe $safe",
    '# HELP vo3lkr_automations_manager_mode_active Whether manager mode is ACTIVE.',
    '# TYPE vo3lkr_automations_manager_mode_active gauge',
    "vo3lkr_automations_manager_mode_active $active",
    '# HELP vo3lkr_automations_manager_last_result_ok Whether last task result equals 0.',
    '# TYPE vo3lkr_automations_manager_last_result_ok gauge',
    "vo3lkr_automations_manager_last_result_ok $resultOk",
    '# HELP vo3lkr_automations_manager_log_exists Whether manager.log exists.',
    '# TYPE vo3lkr_automations_manager_log_exists gauge',
    "vo3lkr_automations_manager_log_exists $logExists",
    '# HELP vo3lkr_automations_manager_seconds_since_last_run Seconds since last run (-1 if unknown).',
    '# TYPE vo3lkr_automations_manager_seconds_since_last_run gauge',
    "vo3lkr_automations_manager_seconds_since_last_run $secondsSinceLastRun"
  )

  Set-Content -LiteralPath $outPath -Value ($lines -join "`n") -Encoding utf8
  Write-Output ($lines -join "`n")
}

function Invoke-AutomationsManagerSnapshot {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  Write-Host "=== Automations Manager Snapshot ===" -ForegroundColor Cyan
  $null = Invoke-AutomationsManagerStatusJson -RepoRoot $RepoRoot
  $null = Invoke-AutomationsManagerStatusPrometheus -RepoRoot $RepoRoot
  $null = Invoke-AutomationsManagerBrokerStatusJson -RepoRoot $RepoRoot
  $null = Invoke-AutomationsManagerBrokerStatusPrometheus -RepoRoot $RepoRoot
  Invoke-AutomationsManagerGate -RepoRoot $RepoRoot
  Write-Host "[OK] Snapshot artifacts written:" -ForegroundColor Green
  Write-Host ("      {0}" -f (Join-Path $RepoRoot 'output/AUTOMATIONS_MANAGER_STATUS.json')) -ForegroundColor DarkGray
  Write-Host ("      {0}" -f (Join-Path $RepoRoot 'output/AUTOMATIONS_MANAGER_STATUS.prom')) -ForegroundColor DarkGray
  Write-Host ("      {0}" -f (Join-Path $RepoRoot 'output/AUTOMATIONS_MANAGER_BROKER_STATUS.json')) -ForegroundColor DarkGray
  Write-Host ("      {0}" -f (Join-Path $RepoRoot 'output/AUTOMATIONS_MANAGER_BROKER_STATUS.prom')) -ForegroundColor DarkGray
  Write-Host ("      {0}" -f (Join-Path $RepoRoot 'output/AUTOMATIONS_MANAGER_GATE.json')) -ForegroundColor DarkGray
}

function Invoke-AutomationsManagerGate {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot
  )

  $jsonRaw = Invoke-AutomationsManagerStatusJson -RepoRoot $RepoRoot
  $status = $jsonRaw | ConvertFrom-Json
  $reasons = @()
  $maxStaleSeconds = 1200
  $rawStale = ($env:VO3LKR_AUTOMATIONS_GATE_MAX_STALE_SECONDS ?? '').Trim()
  if ($rawStale) {
    $parsedStale = 0
    if ([int]::TryParse($rawStale, [ref]$parsedStale) -and $parsedStale -ge 60) {
      $maxStaleSeconds = $parsedStale
    }
  }

  if (-not $status.task_installed) { $reasons += 'task_not_installed' }
  if (-not $status.enabled) { $reasons += 'task_disabled' }
  if ($status.state -ne 'Ready') { $reasons += ("task_state_{0}" -f ($status.state ?? 'unknown')) }
  if ($status.last_result -ne 0) { $reasons += ("last_result_{0}" -f ($status.last_result ?? 'unknown')) }

  $secondsSinceLastRun = -1
  if ($status.last_run_time) {
    $rawLastRun = [string]$status.last_run_time
    try {
      $last = [DateTimeOffset]::ParseExact($rawLastRun, 'o', [Globalization.CultureInfo]::InvariantCulture)
      $secondsSinceLastRun = [Math]::Max(0, [DateTimeOffset]::Now.ToUnixTimeSeconds() - $last.ToUnixTimeSeconds())
    }
    catch {
      try {
        $tmp = [DateTimeOffset]::MinValue
        if ([DateTimeOffset]::TryParse($rawLastRun, [Globalization.CultureInfo]::InvariantCulture, [Globalization.DateTimeStyles]::RoundtripKind, [ref]$tmp)) {
          $secondsSinceLastRun = [Math]::Max(0, [DateTimeOffset]::Now.ToUnixTimeSeconds() - $tmp.ToUnixTimeSeconds())
        }
      }
      catch { $secondsSinceLastRun = -1 }
    }
  }
  if ($secondsSinceLastRun -lt 0) {
    $reasons += 'last_run_unknown'
  }
  elseif ($secondsSinceLastRun -gt $maxStaleSeconds) {
    $reasons += ("last_run_stale_{0}s" -f $secondsSinceLastRun)
  }

  if (-not $status.log_exists) { $reasons += 'log_missing' }

  $pass = ($reasons.Count -eq 0)
  $gate = [pscustomobject]@{
    timestamp = (Get-Date).ToString('o')
    pass = $pass
    reasons = $reasons
    max_stale_seconds = $maxStaleSeconds
    seconds_since_last_run = $secondsSinceLastRun
    mode = $status.mode
    source_status_file = (Join-Path $RepoRoot 'output/AUTOMATIONS_MANAGER_STATUS.json')
  }

  $outPath = Join-Path $RepoRoot 'output/AUTOMATIONS_MANAGER_GATE.json'
  $gateJson = $gate | ConvertTo-Json -Depth 8
  Set-Content -LiteralPath $outPath -Value $gateJson -Encoding utf8

  if ($pass) {
    Write-Host "[OK] Automations manager gate passed." -ForegroundColor Green
    Write-Host ("      mode={0} seconds_since_last_run={1} threshold={2}" -f $status.mode, $secondsSinceLastRun, $maxStaleSeconds) -ForegroundColor DarkGray
    return
  }

  Write-Host "[FAIL] Automations manager gate failed." -ForegroundColor Red
  Write-Host ("       reasons: {0}" -f ($reasons -join ', ')) -ForegroundColor Red
  exit 2
}

function Resolve-AutopilotHome {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$DetectedVo3lkrRoot
  )

  $envHome = ($env:VO3LK3R_HOME ?? '').Trim()
  if ($envHome) {
    try {
      $candidate = (Resolve-Path -LiteralPath $envHome).Path
      if (Test-Path -LiteralPath $candidate) {
        return $candidate
      }
    }
    catch {
      # ignore
    }
  }

  if ($DetectedVo3lkrRoot) {
    return $DetectedVo3lkrRoot
  }

  if ($IsWindows) {
    $userProfile = ($env:USERPROFILE ?? '').Trim()
    if ($userProfile) {
      $candidate = Join-Path $userProfile 'Vo3lk3r'
      if (Test-Path -LiteralPath $candidate) {
        return (Resolve-Path -LiteralPath $candidate).Path
      }
    }
  }

  return $null
}

function Resolve-AutopilotDate {
  param(
    [string]$Date
  )

  if (-not $Date) {
    return (Get-Date).ToString('yyyy-MM-dd')
  }

  try {
    $null = [DateTime]::ParseExact($Date, 'yyyy-MM-dd', [System.Globalization.CultureInfo]::InvariantCulture)
    return $Date
  }
  catch {
    throw "Invalid -Date '$Date' (expected YYYY-MM-DD)"
  }
}

function Resolve-AutopilotPaths {
  [CmdletBinding()]
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$AutopilotHome,
    [string]$Config,
    [string]$SsoTRoot,
    [string]$Out,
    [string]$StatepackOut,
    [string]$DateStr
  )

  if (-not $DateStr) {
    $DateStr = Get-Date -Format "yyyy-MM-dd"
  }

  $repoRootFull = [System.IO.Path]::GetFullPath($RepoRoot)
  $autoHomeEff = if ($AutopilotHome) { [System.IO.Path]::GetFullPath($AutopilotHome) } else { $repoRootFull }

  if (-not $Out) { $Out = 'out' }
  if (-not $SsoTRoot) { $SsoTRoot = '01_SYSTEM' }
  if (-not $Config) { $Config = '01_SYSTEM\config\autopilot.json' }

  function Resolve-PathFromBase([string]$PathValue, [string]$BasePath) {
    if ([System.IO.Path]::IsPathRooted($PathValue)) {
      return [System.IO.Path]::GetFullPath($PathValue)
    }
    return [System.IO.Path]::GetFullPath((Join-Path $BasePath $PathValue))
  }

  $outRel = $Out
  $outAbs = Resolve-PathFromBase -PathValue $Out -BasePath $repoRootFull

  $ssotAbs = Resolve-PathFromBase -PathValue $SsoTRoot -BasePath $autoHomeEff

  $configAbs = Resolve-PathFromBase -PathValue $Config -BasePath $autoHomeEff

  $templateAbs = [System.IO.Path]::GetFullPath((Join-Path $autoHomeEff '01_SYSTEM\base\CONNECTOR_CONFIG.template.json'))
  $dailyDirAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull "output\daily"))
  $digestAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull "output\digest_$DateStr"))
  $outputAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull 'output'))
  $exportsAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull 'exports'))
  $templatesAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull 'templates'))
  $preflightAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull 'output\preflight'))
  $opsAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull 'output\ops'))
  $casepackOutAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull 'output\casepacks'))
  $supportpackOutAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull 'output\supportpacks'))

  # StatepackOut must stay inside repo root; reuse verify rules.
  if (-not $StatepackOut) { $StatepackOut = 'exports' }
  $statepackOutRel = $StatepackOut
  $statepackOutAbs = $null
  if ([System.IO.Path]::IsPathRooted($StatepackOut)) {
    $candidate = [System.IO.Path]::GetFullPath($StatepackOut)
    if ($candidate.StartsWith($repoRootFull, [System.StringComparison]::OrdinalIgnoreCase)) {
      $statepackOutRel = $candidate.Substring($repoRootFull.Length).TrimStart('\\', '/')
      $statepackOutAbs = $candidate
    }
    else {
      throw "StatepackOut must be a path inside the repo root (relative preferred). Given: $StatepackOut"
    }
  }
  else {
    $statepackOutAbs = [System.IO.Path]::GetFullPath((Join-Path $repoRootFull $StatepackOut))
  }

  return [pscustomobject]@{
    repo_root           = $repoRootFull
    vo3lkr_home         = $autoHomeEff
    out_rel             = $outRel
    out_abs             = $outAbs
    output_abs          = $outputAbs
    exports_abs         = $exportsAbs
    templates_abs       = $templatesAbs
    preflight_abs       = $preflightAbs
    ops_abs             = $opsAbs
    casepack_out_abs    = $casepackOutAbs
    supportpack_out_abs = $supportpackOutAbs
    ssot_root_abs       = $ssotAbs
    config_abs          = $configAbs
    template_abs        = $templateAbs
    daily_dir_abs       = $dailyDirAbs
    digest_abs          = $digestAbs
    statepack_out_rel   = $statepackOutRel
    statepack_out_abs   = $statepackOutAbs
  }
}

function Ensure-AutopilotConfig {
  param(
    [Parameter(Mandatory = $true)][string]$ConfigPath,
    [Parameter(Mandatory = $true)][string]$TemplatePath
  )

  if (Test-Path -LiteralPath $ConfigPath) {
    return @{ ensured = $true; action = 'exists'; path = $ConfigPath }
  }

  if (Test-Path -LiteralPath $TemplatePath) {
    try {
      $destDir = Split-Path -Parent $ConfigPath
      New-DirectoryIfMissing -Path $destDir
      Copy-Item -LiteralPath $TemplatePath -Destination $ConfigPath
      Write-Host "[WRITE] $ConfigPath (copied from template)" -ForegroundColor Green
      return @{ ensured = $true; action = 'copied_template'; path = $ConfigPath; template = $TemplatePath }
    }
    catch {
      $msg = ($_.Exception.Message ?? "copy failed")
      throw "Failed to create CONNECTOR_CONFIG.json from template. Template: $TemplatePath. Target: $ConfigPath. Error: $msg"
    }
  }

  # No template file available. Create a minimal config so Python can apply builtin defaults.
  try {
    $destDir = Split-Path -Parent $ConfigPath
    New-DirectoryIfMissing -Path $destDir
    Set-Content -LiteralPath $ConfigPath -Value "{}" -Encoding utf8
    Write-Host "[WRITE] $ConfigPath (created minimal config; template missing)" -ForegroundColor Yellow
    Write-Host "[INFO] To customize connectors, add template: $TemplatePath" -ForegroundColor Yellow
    return @{ ensured = $true; action = 'created_minimal'; path = $ConfigPath; template = $TemplatePath }
  }
  catch {
    $msg = ($_.Exception.Message ?? 'write failed')
    throw "Missing CONNECTOR_CONFIG.json and template, and failed to create minimal config. Please run bootstrap or restore template. Expected config: $ConfigPath. Expected template: $TemplatePath. Error: $msg"
  }
}

function Invoke-AutopilotStatepack {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$StatepackOutRel,
    [Parameter(Mandatory = $true)][string]$StatepackOutAbs,
    [Parameter(Mandatory = $true)][string]$StatepackPrefix
  )

  $exportsDir = (Resolve-Path -LiteralPath $StatepackOutAbs).Path
  $before = @{}
  Get-ChildItem -LiteralPath $exportsDir -Filter "${StatepackPrefix}_*.zip" -ErrorAction SilentlyContinue | ForEach-Object {
    $before[$_.FullName] = $true
  }

  $makeZipScript = Join-Path $RepoRoot 'tools\make_repo_root_zip.ps1'
  if (-not (Test-Path -LiteralPath $makeZipScript)) {
    throw "Statepack script not found: $makeZipScript"
  }

  New-DirectoryIfMissing -Path $StatepackOutAbs
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $makeZipScript -OutDir $StatepackOutRel -Prefix $StatepackPrefix | Out-Host
  if ($LASTEXITCODE -ne 0) {
    throw "Statepack build failed with exit code: $LASTEXITCODE"
  }

  $after = @()
  Get-ChildItem -LiteralPath $exportsDir -Filter "${StatepackPrefix}_*.zip" -ErrorAction SilentlyContinue | ForEach-Object {
    if (-not $before.ContainsKey($_.FullName)) {
      $after += $_.FullName
    }
  }

  if (-not $after -or $after.Count -le 0) {
    # Fallback: choose latest matching zip.
    $latest = Get-ChildItem -LiteralPath $exportsDir -Filter "${StatepackPrefix}_*.zip" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime | Select-Object -Last 1
    if (-not $latest) {
      throw "Statepack ZIP not found in: $exportsDir"
    }
    return $latest.FullName
  }

  return ($after | Sort-Object | Select-Object -First 1)
}

function Write-AutopilotSummary {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][psobject]$Summary,
    [Parameter(Mandatory = $true)][string]$FileStamp
  )

  if (-not ($Summary.PSObject.Properties.Name -contains 'counts')) {
    $Summary | Add-Member -MemberType NoteProperty -Name counts -Value $null -Force
  }

  $outDir = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output'))
  New-DirectoryIfMissing -Path $outDir

  $jsonPath = Join-Path $outDir 'AUTOPILOT_SUMMARY.json'
  $mdPath = Join-Path $outDir 'AUTOPILOT_SUMMARY.md'

  $jsonTsPath = Join-Path $outDir "AUTOPILOT_SUMMARY_${FileStamp}.json"
  $mdTsPath = Join-Path $outDir "AUTOPILOT_SUMMARY_${FileStamp}.md"

  $json = $Summary | ConvertTo-Json -Depth 30
  Set-Content -LiteralPath $jsonPath -Value $json -Encoding utf8
  Set-Content -LiteralPath $jsonTsPath -Value $json -Encoding utf8

  $lines = @(
    '# AUTOPILOT SUMMARY',
    '',
    "- timestamp: $($Summary.timestamp)",
    "- date: $($Summary.date)",
    "- verify: $($Summary.verify_ran) (ok=$($Summary.verify_ok))",
    "- daily: ok=$($Summary.daily_ok)",
    "- statepack: $($Summary.statepack_ran) (ok=$($Summary.statepack_ok))",
    '',
    '## Paths',
    "- out: $($Summary.paths.out)",
    "- ssot_root: $($Summary.paths.ssot_root)",
    "- config: $($Summary.paths.config)",
    "- digest: $($Summary.paths.digest)",
    "- statepack: $($Summary.paths.statepack)",
    "- reason: $($Summary.reason_code)",
    '',
    '## Exit Codes',
    "- verify: $($Summary.exit_codes.verify)",
    "- daily: $($Summary.exit_codes.daily)",
    "- statepack: $($Summary.exit_codes.statepack)",
    "- work_done: $($Summary.work_done)"
  )

  $cnt = $Summary.counts
  $lines += ''
  $lines += '## Counts'
  $lines += ("- ingested: {0}" -f ($cnt?.ingested ?? ''))
  $lines += ("- queued: {0}" -f ($cnt?.queued ?? ''))
  $lines += ("- built: {0}" -f ($cnt?.built ?? ''))
  $lines += ("- casepacks: {0}" -f ($cnt?.casepacks ?? ''))
  if ($cnt?.notes) {
    $lines += ("- notes: {0}" -f (($cnt.notes | Where-Object { $_ }) -join '; '))
  }

  Set-Content -LiteralPath $mdPath -Value ($lines -join "`n") -Encoding utf8
  Set-Content -LiteralPath $mdTsPath -Value ($lines -join "`n") -Encoding utf8
  Write-Host "[OK] Autopilot summary written: $jsonPath" -ForegroundColor Green
  Write-Host "[OK] Autopilot summary written: $mdPath" -ForegroundColor Green

  return [pscustomobject]@{
    json    = $jsonPath
    md      = $mdPath
    json_ts = $jsonTsPath
    md_ts   = $mdTsPath
  }
}

function Get-ContentQueueCounts {
  param([string]$CsvPath)

  $counts = [pscustomobject]@{
    total = 0
    new   = 0
    ready = 0
    built = 0
  }

  if (-not $CsvPath) { return $counts }
  if (-not (Test-Path -LiteralPath $CsvPath)) { return $counts }

  try {
    $rows = Import-Csv -LiteralPath $CsvPath
    foreach ($r in $rows) {
      $counts.total++
      $st = (($r.status ?? '').ToString()).ToLowerInvariant()
      if ($st -eq 'new') { $counts.new++ }
      if ($st -eq 'ready') { $counts.ready++ }
      if ($st -eq 'built') { $counts.built++ }
    }
  }
  catch {
    # fail-soft: return zeros
  }
  return $counts
}

function Get-CasepackCount {
  param([string]$Dir)
  if (-not $Dir) { return 0 }
  if (-not (Test-Path -LiteralPath $Dir)) { return 0 }
  try {
    return (Get-ChildItem -LiteralPath $Dir -Filter '*CASEPACK*.zip' -ErrorAction SilentlyContinue | Measure-Object).Count
  }
  catch { return 0 }
}

$RepoRoot = Get-RepoRoot -ScriptRoot $PSScriptRoot
$DetectedVo3lkrRoot = Try-Detect-Vo3lkrRoot -RepoRoot $RepoRoot
Assert-Vo3lkrRootOrExplain -RepoRoot $RepoRoot -DetectedVo3lkrRoot $DetectedVo3lkrRoot

$Vo3lkrRoot = if ($DetectedVo3lkrRoot) {
  $DetectedVo3lkrRoot
}
else {
  [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'Vo3lk3r'))
}

switch ($Command) {
  'audit' { Invoke-Audit -Vo3lkrRoot $Vo3lkrRoot -RepoRoot $RepoRoot }
  'bootstrap' { Invoke-Bootstrap -Vo3lkrRoot $Vo3lkrRoot -RepoRoot $RepoRoot -Overwrite:$Overwrite }
  'verify' {
    $verifyParams = @{
      RepoRoot        = $RepoRoot
      Vo3lkrRoot      = $Vo3lkrRoot
      InputPath       = $InputPath
      Out             = $Out
      StatepackOut    = $StatepackOut
      StatepackPrefix = $StatepackPrefix
    }

    if ($SkipVenv) { $verifyParams.SkipVenv = $true }
    if ($SkipDeps) { $verifyParams.SkipDeps = $true }
    if ($SkipCompile) { $verifyParams.SkipCompile = $true }
    if ($SkipTests) { $verifyParams.SkipTests = $true }
    if ($Smoke) { $verifyParams.Smoke = $true }
    if ($SkipAudit) { $verifyParams.SkipAudit = $true }
    if ($SkipStatepack) { $verifyParams.SkipStatepack = $true }
    if ($CI) { $verifyParams.CI = $true }
    if ($null -ne $StrictGate) { $verifyParams.StrictGate = $StrictGate }

    Invoke-Verify @verifyParams
  }
  'version' {
    $venvPython = Get-VenvPythonPath -RepoRoot $RepoRoot
    if (Test-Path -LiteralPath $venvPython) {
      & $venvPython -c "from src.version import __version__; print(__version__)"
    }
    else {
      # Fallback: Parse pyproject.toml directly if venv is missing
      $tomlPath = Join-Path $RepoRoot "pyproject.toml"
      if (Test-Path -LiteralPath $tomlPath) {
        $content = Get-Content -LiteralPath $tomlPath -Raw
        if ($content -match 'version\s*=\s*["'']([^"'']+)["'']') {
          Write-Output $matches[1]
        }
        else {
          Write-Error "Version not found in pyproject.toml"
          exit 1
        }
      }
      else {
        Write-Error "Version source not found (venv missing, pyproject.toml missing)"
        exit 1
      }
    }
  }
  'autopilot' {
    try {
      # --- PHASE 7: Robust Autopilot Orchestrator ---
      $startedAt = Get-Date
      $stamp = $startedAt.ToString('o')
      $fileStamp = $startedAt.ToString('yyyy-MM-dd_HHmmss')
      $dateStr = Resolve-AutopilotDate -Date $Date
      $dailyDigestPath = ''
      $paths = $null
      $debugPaths = $env:VO3LK3R_DEBUG_PATHS -eq '1'
      $autoHome = if ($DetectedVo3lkrRoot) { $DetectedVo3lkrRoot } else { $RepoRoot }
      try {
        $paths = Resolve-AutopilotPaths -RepoRoot $RepoRoot -DateStr $dateStr -AutopilotHome $autoHome -StatepackOut $StatepackOut
        if ($paths) {
          $dailyDigestPath = $paths.digest_abs
        }
      }
      catch {
        Write-Warning "Autopilot paths init failed: $($_.Exception.Message)"
        $paths = $null
      }
      $runStamp = $startedAt.ToString('yyyyMMdd_HHmmss')
      $runSha = ''
      try { $runSha = (& git -C $RepoRoot rev-parse --short HEAD 2>$null).Trim() } catch { $runSha = '' }
      $runId = if ($runSha) { "$runStamp`_$runSha" } else { $runStamp }
      $autopilotDir = Join-Path $RepoRoot "output/autopilot/$fileStamp"
      $lockDir = Join-Path $RepoRoot "output/_locks"
      $lockFile = Join-Path $lockDir "autopilot.lock"
      New-Item -ItemType Directory -Force -Path $autopilotDir | Out-Null
      New-Item -ItemType Directory -Force -Path $lockDir | Out-Null
      Write-Host "AUTOPILOT_RUN_ID=$runId" -ForegroundColor Cyan

      # Lock: prevent concurrent runs
      if (Test-Path $lockFile) {
        $lockInfo = Get-Content $lockFile -Raw
        Write-Host "[ERROR] Autopilot lock exists: $lockFile`n$lockInfo" -ForegroundColor Red
        exit 99
      }
      $procId = $PID
      $lockObj = @{ pid = $procId; started_at = $stamp }
      $lockObj | ConvertTo-Json | Set-Content $lockFile -Encoding UTF8
      try {
        function Invoke-Step {
          param([string]$Name, [scriptblock]$Script, [ref]$Steps, [ref]$Outputs, [ref]$Errors, [switch]$DryRun, [string]$CommandText)
          $stepStart = Get-Date
          Write-Host "[AUTOPILOT] Step: $Name ..." -ForegroundColor Cyan
          if ($DryRun) {
            Write-Host "[DRYRUN] Would run: $Name" -ForegroundColor Yellow
            $Steps.Value += @{ name = $Name; status = 'dryrun'; duration_s = 0; exit_code = $null; command = $CommandText; notes = 'dry-run' }
            return 0
          }
          try {
            $global:LASTEXITCODE = 0
            $result = & $Script
            $exitCode = $global:LASTEXITCODE
            if ($exitCode -ne 0) { throw "ExitCode=$exitCode" }
            $stepEnd = Get-Date
            $Steps.Value += @{ name = $Name; status = 'ok'; duration_s = [Math]::Round(($stepEnd - $stepStart).TotalSeconds, 2); exit_code = $exitCode; command = $CommandText; notes = '' }
            if ($result) { $Outputs.Value += $result }
            return 0
          }
          catch {
            $stepEnd = Get-Date
            $err = $_.Exception.Message
            $exitCode = if ($global:LASTEXITCODE) { $global:LASTEXITCODE } else { $null }
            $Steps.Value += @{ name = $Name; status = 'fail'; duration_s = [Math]::Round(($stepEnd - $stepStart).TotalSeconds, 2); exit_code = $exitCode; command = $CommandText; notes = $err }
            $Errors.Value += @{ step = $Name; error = $err; command = $CommandText; exit_code = $exitCode }
            throw "Step failed: $($Name): $($err)"
          }
        }

        # Load config
        Write-Host "[DEBUG] RepoRoot: $RepoRoot" -ForegroundColor Magenta
        $configPath = Join-Path $RepoRoot '01_SYSTEM/config/autopilot.json'

        # Prefer explicit config path if provided via parameter
        if ($Config) {
          $configPath = $Config
        }

        $fileConfig = @{}
        if (Test-Path $configPath) {
          try {
            Write-Host "[DEBUG] Loading config from: $configPath" -ForegroundColor Magenta
            $raw = Get-Content -LiteralPath $configPath -Raw
            $fileConfig = ConvertFrom-Json -InputObject $raw
          }
          catch {
            Write-Host "[ERROR] Failed to load config: $_" -ForegroundColor Red
          }
        }
        else {
          if ($Config) {
            Write-Host "[WARN] Config file not found at $configPath" -ForegroundColor Yellow
          }
        }

        # Parse flags and merge with config
        $verifyFlag = if ($SkipVerify.IsPresent) { $false } elseif ($Verify.IsPresent) { $Verify } else { $($fileConfig.verify ?? $true) }
        $ingestFlag = if ($SkipDaily.IsPresent) { $false } elseif ($Ingest.IsPresent) { $Ingest } else { $($fileConfig.ingest ?? $true) }
        $contentFlag = if ($SkipDaily.IsPresent) { $false } elseif ($Content.IsPresent) { $Content } else { $($fileConfig.content ?? $true) }
        $casePackFlag = if ($SkipDaily.IsPresent) { $false } elseif ($PSBoundParameters.ContainsKey('CasePack')) { ($CasePack -match '^(true|1)$') } else { $($fileConfig.case_pack ?? $true) }
        $complianceFlag = if ($SkipDaily.IsPresent) { $false } elseif ($ComplianceSnapshot.IsPresent) { $ComplianceSnapshot } else { $($fileConfig.compliance_snapshot ?? $false) }

        $flags = @{
          verify              = $verifyFlag
          ingest              = $ingestFlag
          connectors          = $Connectors ? $Connectors : $($fileConfig.connectors ?? @('telegram'))
          content             = $contentFlag
          content_limit       = $ContentLimit ? $ContentLimit : $($fileConfig.content_limit ?? 1)
          content_next        = $ContentNext.IsPresent ? $ContentNext : $($fileConfig.content_next ?? $true)
          case_pack           = $casePackFlag
          case_id             = $CaseId ? $CaseId : $($fileConfig.case_id)
          compliance_snapshot = $complianceFlag
          snapshot_mode       = $SnapshotMode ? $SnapshotMode : $($fileConfig.snapshot_mode ?? 'daily')
          date_from           = $DateFrom ? $DateFrom : $($fileConfig.date_from)
          date_to             = $DateTo ? $DateTo : $($fileConfig.date_to)
          snapshot_out        = $SnapshotOut ? $SnapshotOut : $($fileConfig.snapshot_out ?? 'exports')
          build_statepack     = $BuildStatepack.IsPresent ? $BuildStatepack : $($fileConfig.build_statepack ?? $true)
          build_supportpack   = $BuildSupportpack.IsPresent ? $BuildSupportpack : $($fileConfig.build_supportpack ?? $false)
          daily_report        = $Daily.IsPresent
          dry_run             = $DryRun.IsPresent
        }

        Write-Host "[DEBUG] Flags: $($flags | ConvertTo-Json -Depth 2 -Compress)" -ForegroundColor Magenta

        $steps = @(); $outputs = @(); $errors = @();
        $failureStep = $null
        $failureMessage = $null
        $failureCommand = $null
        $statepackPath = $null
        $supportpackPath = $null
        $artifacts = @()
        $stepsRef = [ref]$steps; $outputsRef = [ref]$outputs; $errorsRef = [ref]$errors

        $venvPython = [System.IO.Path]::GetFullPath((Get-VenvPythonPath -RepoRoot $RepoRoot))
        if (-not (Test-Path -LiteralPath $venvPython)) {
          throw "Repo-local venv python not found: $venvPython. Run: pwsh ./vo3lkr.ps1 verify (or bootstrap)"
        }

        $contentCsvPath = Join-Path $RepoRoot '01_SYSTEM/registers/content_queue.csv'
        $cqCountsBefore = Get-ContentQueueCounts -CsvPath $contentCsvPath
        $casepackDir = Join-Path $RepoRoot 'output/casepacks'
        $casepackCountBefore = Get-CasepackCount -Dir $casepackDir
        $countsObj = $null

        try {
          # Step: verify
          if ($flags.verify) {
            $cmdArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $RepoRoot 'vo3lkr.ps1'), 'verify', '-SkipStatepack', '-CI')
            if ($Smoke.IsPresent) { $cmdArgs += '-Smoke' }
            if ($null -ne $StrictGate) { $cmdArgs += "-StrictGate:$StrictGate" }
            $cmdText = "pwsh $($cmdArgs -join ' ')"
            Invoke-Step 'verify' { & pwsh @cmdArgs } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run -CommandText $cmdText
          }
          # Step: ingest
          if ($flags.ingest) {
            $conns = $flags.connectors
            if ($conns -is [string]) { $conns = @($conns) }
            $cmdArgs = @('-m', 'src.ingest', '--connectors') + $conns + @('--ssot-root', '01_SYSTEM', '--out', 'output')
            $cmdText = "$venvPython $($cmdArgs -join ' ')"
            Invoke-Step 'ingest' { & $venvPython @cmdArgs } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run -CommandText $cmdText
          }
          # Step: content_build
          if ($flags.content) {
            $cmdArgs = @('-m', 'src.content_build', '--ssot-root', '01_SYSTEM', '--next', '--limit', $flags.content_limit, '--out', 'output')
            $cmdText = "$venvPython $($cmdArgs -join ' ')"
            Invoke-Step 'content_build' { & $venvPython @cmdArgs } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run -CommandText $cmdText
          }
          # Step: case_pack
          if ($flags.case_pack) {
            $effectiveCaseId = $flags.case_id
            if (-not $effectiveCaseId) {
              Write-Host "[WARN] case_pack skipped: no case_id provided (flag or config)" -ForegroundColor Yellow
            }
            else {
              $casepackPath = $null
              Invoke-Step 'case_pack' {
                $outDir = Join-Path $RepoRoot 'output/casepacks'
                $args = @('-m', 'src.case_pack', '--ssot-root', '01_SYSTEM', '--case-id', $effectiveCaseId, '--out', $outDir)
                $cpOut = & $venvPython @args
                if ($LASTEXITCODE -ne 0) { throw "case_pack failed (exit $LASTEXITCODE)" }
                $cpLines = @($cpOut -split "`n")
                $cpPathLine = ($cpLines | Where-Object { $_ -match '^CASEPACK_PATH=' } | Select-Object -First 1)
                if (-not $cpPathLine) { throw "CASEPACK_PATH not reported" }
                $path = $cpPathLine -replace '^CASEPACK_PATH=', '' | ForEach-Object { $_.Trim() }
                if (-not $path) { throw "CASEPACK_PATH empty" }
                if (-not (Test-Path -LiteralPath $path)) { throw "CASEPACK_PATH not found: $path" }
                $casepackPath = $path
                Write-Host "CASEPACK_PATH=$path" -ForegroundColor Cyan
                $cpOut
              } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run -CommandText "$venvPython $('-m src.case_pack --ssot-root 01_SYSTEM --case-id {0} --out {1}' -f $effectiveCaseId, (Join-Path $RepoRoot 'output/casepacks'))"
            }
          }
          # Step: compliance_snapshot
          if ($flags.compliance_snapshot) {
            $snapArgs = @('--ssot-root', '01_SYSTEM', '--out', $flags.snapshot_out)
            if ($flags.case_id) { $snapArgs += @('--case-id', $flags.case_id) }
            if ($flags.date_from) { $snapArgs += @('--date-from', $flags.date_from) }
            if ($flags.date_to) { $snapArgs += @('--date-to', $flags.date_to) }
            $cmdText = "$venvPython -m src.compliance_snapshot $($snapArgs -join ' ')"
            Invoke-Step 'compliance_snapshot' { & $venvPython -m src.compliance_snapshot @snapArgs } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run -CommandText $cmdText
          }
          # Step: statepack
          if ($flags.build_statepack) {
            $statepackPathRef = [ref]$statepackPath
            Invoke-Step 'statepack' {
              if ($env:VO3LK3R_TEST_FAIL_STATEPACK -eq '1') { throw "forced fail (test)" }
              $spPath = (& pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot 'tools\make_repo_root_zip.ps1') -OutDir exports -Prefix 'VO3LK3R_STATEPACK' | Select-Object -Last 1)
              if ($spPath) {
                $spPath = $spPath.Trim()
                if ($spPath -match '^STATEPACK_PATH=') {
                  $spPath = $spPath -replace '^STATEPACK_PATH=', ''
                }
              }
              if (-not $spPath) { throw "Statepack path missing (no output from make_repo_root_zip.ps1)" }
              if (-not (Test-Path -LiteralPath $spPath)) { throw "Statepack path not found: $spPath" }
              $statepackPathRef.Value = $spPath

              Write-Host "STATEPACK_PATH=$spPath" -ForegroundColor Cyan

              # Optional metadata file for machine reads
              try {
                Add-Type -AssemblyName System.IO.Compression.FileSystem -ErrorAction SilentlyContinue | Out-Null
                $zipItem = Get-Item -LiteralPath $spPath
                $zipObj = [System.IO.Compression.ZipFile]::OpenRead($spPath)
                $entryCount = $zipObj.Entries.Count
                $zipObj.Dispose()

                $meta = [pscustomobject]@{
                  path    = $spPath
                  bytes   = $zipItem.Length
                  entries = $entryCount
                  ts      = (Get-Date).ToString('o')
                }
                $metaPath = Join-Path $RepoRoot 'output/statepack_last.json'
                $metaDir = Split-Path -Parent $metaPath
                if (-not (Test-Path -LiteralPath $metaDir)) { New-Item -ItemType Directory -Path $metaDir -Force | Out-Null }
                $meta | ConvertTo-Json | Set-Content -LiteralPath $metaPath -Encoding UTF8
                Write-Host "[STATEPACK] entries=$entryCount bytes=$($zipItem.Length) meta=$metaPath" -ForegroundColor Cyan
              }
              catch {
                Write-Host "[WARN] Failed to write statepack meta: $($_.Exception.Message)" -ForegroundColor Yellow
              }

              $spPath
            } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run -CommandText "pwsh -File tools\\make_repo_root_zip.ps1 -OutDir exports -Prefix VO3LK3R_STATEPACK"
          }
          # Step: supportpack
          if ($flags.build_supportpack) {
            $cmdText = "pwsh -File tools\\supportpack.ps1 -Verify:\$false -Smoke:\$false -BuildStatepack:\$false"
            Invoke-Step 'supportpack' {
              $spOut = & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot 'tools\supportpack.ps1') -Verify:$false -Smoke:$false -BuildStatepack:$false
              try {
                $latest = Get-ChildItem -LiteralPath (Join-Path $RepoRoot 'exports') -Filter 'VO3LK3R_SUPPORTPACK_*.zip' -ErrorAction SilentlyContinue |
                Sort-Object LastWriteTime | Select-Object -Last 1
                if ($latest) { $script:supportpackPath = $latest.FullName }
              }
              catch { }
              $spOut
            } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run -CommandText $cmdText
          }
          # Step: daily report
          if ($flags.daily_report) {
            Invoke-Step 'daily' {
              $dailyOut = & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $RepoRoot 'tools\daily_run.ps1')
              $dailyLines = @($dailyOut -split "`n")
              $dailyPathLine = $dailyLines | Where-Object { $_ -match '^DAILY_REPORT_PATH=' } | Select-Object -First 1
              if ($dailyPathLine) {
                Write-Host $dailyPathLine -ForegroundColor Cyan
              }
              $dailyOut
            } $stepsRef $outputsRef $errorsRef -DryRun:$flags.dry_run -CommandText "pwsh -File tools\\daily_run.ps1"
          }
        }
        catch {
          if (-not $failureStep) { $failureStep = 'autopilot' }
          if (-not $failureMessage) { $failureMessage = $_.Exception.Message }
        }

        # Write summary and log
        $finishedAt = Get-Date
        $summary = [pscustomobject]@{
          started_at    = $stamp
          finished_at   = $finishedAt.ToString('o')
          git_commit    = (git rev-parse HEAD 2>$null)
          steps         = $steps
          outputs       = $outputs
          errors        = $errors
          autopilot_dir = $autopilotDir
          lock_file     = $lockFile
          config        = $flags
        }
        $summaryPath = Join-Path $autopilotDir 'AUTOPILOT_SUMMARY.json'
        $logPath = Join-Path $autopilotDir 'autopilot.log'
        $summary | ConvertTo-Json -Depth 30 | Set-Content $summaryPath -Encoding UTF8
        $steps | Out-String | Set-Content $logPath -Encoding UTF8
        # Write manifest/sha for summary
        $manifest = @{ path = $summaryPath; sha256 = (Get-FileHash $summaryPath -Algorithm SHA256).Hash; bytes = (Get-Item $summaryPath).Length; created_at = $finishedAt.ToString('o'); kind = 'autopilot_summary' }
        $manifestPath = Join-Path $autopilotDir 'AUTOPILOT_SUMMARY.manifest.json'
        $manifest | ConvertTo-Json | Set-Content $manifestPath -Encoding UTF8
        $shaPath = Join-Path $autopilotDir 'AUTOPILOT_SUMMARY.manifest.sha256'
        (Get-FileHash $manifestPath -Algorithm SHA256).Hash | Set-Content $shaPath -Encoding UTF8

        Write-Host "[OK] Autopilot summary written: $summaryPath" -ForegroundColor Green
        Write-Host "[OK] Autopilot log written: $logPath" -ForegroundColor Green
        Write-Host "[OK] Autopilot manifest written: $manifestPath" -ForegroundColor Green


        $stepsList = @($stepsRef.Value)
        $errorsList = @($errorsRef.Value)

        # Determine overall exit code (0 = success).
        $exitCode = 0
        if ($flags.dry_run) {
          $exitCode = 0
        }
        elseif ($errorsList.Count -gt 0) {
          $exitCode = 1
        }
        elseif (($stepsList | Where-Object { $_.status -eq 'fail' }).Count -gt 0) {
          $exitCode = 1
        }
        elseif ($stepsList.Count -eq 0) {
          $exitCode = 1
          if (-not $failureMessage) { $failureMessage = "No steps executed." }
        }

        if (-not $failureStep -and $errorsList.Count -gt 0) { $failureStep = $errorsList[0].step }
        if (-not $failureMessage -and $errorsList.Count -gt 0) { $failureMessage = $errorsList[0].error }
        if (-not $failureCommand -and $errorsList.Count -gt 0) { $failureCommand = ($errorsList[0].command ?? '') }

        $verifyStep = $stepsList | Where-Object { $_.name -eq 'verify' } | Select-Object -First 1
        $verifyRan = $null -ne $verifyStep
        $verifyOk = $verifyStep -and @('ok', 'dryrun') -contains $verifyStep.status

        $dailySteps = $stepsList | Where-Object { $_.name -in @('ingest', 'content_build', 'case_pack', 'compliance_snapshot') }
        $dailyRan = $dailySteps.Count -gt 0
        $dailyOk = $dailyRan -and (($dailySteps | Where-Object { $_.status -eq 'fail' }).Count -eq 0)

        $statepackStep = $stepsList | Where-Object { $_.name -eq 'statepack' } | Select-Object -First 1
        $statepackRan = $null -ne $statepackStep
        $statepackOk = $statepackStep -and @('ok', 'dryrun') -contains $statepackStep.status

        $verifyExit = $null
        if ($verifyRan) { $verifyExit = if ($verifyOk) { 0 } else { 1 } }

        $dailyExit = $null
        if ($dailyRan) { $dailyExit = if ($dailyOk) { 0 } else { 1 } }

        $statepackExit = $null
        if ($statepackRan) { $statepackExit = if ($statepackOk) { 0 } else { 1 } }

        if ($statepackPath) {
          try {
            $item = Get-Item -LiteralPath $statepackPath
            $artifacts += [pscustomobject]@{ kind = 'statepack'; path = $statepackPath; bytes = $item.Length; last_write = $item.LastWriteTimeUtc.ToString('o') }
          }
          catch { }
        }
        if ($supportpackPath) {
          try {
            $item = Get-Item -LiteralPath $supportpackPath
            $artifacts += [pscustomobject]@{ kind = 'supportpack'; path = $supportpackPath; bytes = $item.Length; last_write = $item.LastWriteTimeUtc.ToString('o') }
          }
          catch { }
        }

        # Compute counts (ingest/content/casepacks) with before/after deltas.
        if (-not $countsObj) {
          $cqAfter = Get-ContentQueueCounts -CsvPath $contentCsvPath
          $casepackAfter = Get-CasepackCount -Dir $casepackDir
          $countsNotes = @()
          $countsObj = [pscustomobject]@{
            ingested  = [int][Math]::Max($cqAfter.total - $cqCountsBefore.total, 0)
            queued    = [int]$cqAfter.new
            built     = [int][Math]::Max($cqAfter.built - $cqCountsBefore.built, 0)
            casepacks = [int][Math]::Max($casepackAfter - $casepackCountBefore, 0)
            notes     = $countsNotes
          }
          if ($countsObj.ingested -le 0) { $countsObj.notes += 'ingest: no new inputs found' }
          if ($countsObj.built -le 0) { $countsObj.notes += 'content_build: no items built' }
        }

        if ($exitCode -ne 0) {
          if (-not $failureStep) { $failureStep = 'unknown' }
          if (-not $failureMessage) { $failureMessage = 'unknown error' }
          if (-not $failureCommand) { $failureCommand = '(unknown)' }
          Write-Host "AUTOPILOT_FAIL_STEP=$failureStep" -ForegroundColor Yellow
          Write-Host "AUTOPILOT_FAIL_CODE=$exitCode" -ForegroundColor Yellow
          try {
            $supportPackPath = New-SupportPack -RepoRoot $RepoRoot -RunId $runId -FailureStep $failureStep -ErrorMessage $failureMessage -ExitCode $exitCode -StatepackPath $statepackPath -AutopilotDir $autopilotDir
            if ($supportPackPath) { Write-Host "SUPPORTPACK_PATH=$supportPackPath" -ForegroundColor Yellow }
          }
          catch {
            Write-Host "[WARN] Failed to build supportpack: $($_.Exception.Message)" -ForegroundColor Yellow
          }
        }

        # Print summary and exit
        $status = if ($exitCode -eq 0) { 'ok' } else { 'fail' }
        $outAbs = $paths?.out_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'out'))
        $outputAbs = $paths?.output_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output'))
        $exportsAbs = $paths?.exports_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'exports'))
        $templatesAbs = $paths?.templates_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'templates'))
        $ssotAbs = $paths?.ssot_root_abs ?? [System.IO.Path]::GetFullPath((Join-Path $autoHome '01_SYSTEM'))
        $configAbs = $paths?.config_abs ?? [System.IO.Path]::GetFullPath((Join-Path $autoHome '01_SYSTEM\config\autopilot.json'))
        $templateAbs = $paths?.template_abs ?? [System.IO.Path]::GetFullPath((Join-Path $autoHome '01_SYSTEM\base\CONNECTOR_CONFIG.template.json'))
        $statepackOutAbs = $paths?.statepack_out_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'exports'))
        $casepackOutAbs = $paths?.casepack_out_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output\casepacks'))
        $supportpackOutAbs = $paths?.supportpack_out_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output\supportpacks'))
        $dailyFolder = $paths?.daily_dir_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output\daily'))
        $preflightAbs = $paths?.preflight_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output\preflight'))
        $opsAbs = $paths?.ops_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output\ops'))
        $dailyDigestPath = $paths?.digest_abs ?? ($dailyDigestPath ?? '')

        $pathsExists = @{}
        $pathsEnsured = @{}
        function Ensure-PathPresence {
          param([string]$Key, [string]$PathValue)
          if (-not $PathValue) { $script:pathsExists[$Key] = $false; $script:pathsEnsured[$Key] = $false; return }
          $exists = Test-Path -LiteralPath $PathValue
          $script:pathsExists[$Key] = $exists
          if (-not $exists) {
            try {
              New-DirectoryIfMissing -Path $PathValue
              $script:pathsEnsured[$Key] = (Test-Path -LiteralPath $PathValue)
            }
            catch {
              $script:pathsEnsured[$Key] = $false
            }
          }
          else {
            $script:pathsEnsured[$Key] = $true
          }
        }

        foreach ($kv in @(
            @{ k = 'out'; v = $outAbs },
            @{ k = 'output'; v = $outputAbs },
            @{ k = 'exports'; v = $exportsAbs },
            @{ k = 'daily_dir'; v = $dailyFolder },
            @{ k = 'preflight_out'; v = $preflightAbs },
            @{ k = 'ops_out'; v = $opsAbs },
            @{ k = 'casepack_out'; v = $casepackOutAbs },
            @{ k = 'supportpack_out'; v = $supportpackOutAbs }
          )) {
          Ensure-PathPresence -Key $kv.k -PathValue $kv.v
        }

        $logPath = Join-Path $autopilotDir 'autopilot.log'
        try {
          ($stepsList | ConvertTo-Json -Depth 20) | Set-Content -LiteralPath $logPath -Encoding utf8
        }
        catch { }

        $mask = { param($p) Mask-PathForSummary -RepoRoot $RepoRoot -Path $p -DebugPaths:$debugPaths }
        $pathsObj = [pscustomobject]@{
          repo_root       = $RepoRoot
          vo3lkr_home     = ($autoHome ?? '')
          out             = $outAbs
          output          = $outputAbs
          exports         = $exportsAbs
          ssot_root       = $ssotAbs
          config          = $configAbs
          template        = $templateAbs
          templates       = $templatesAbs
          daily_dir       = $dailyFolder
          preflight_out   = $preflightAbs
          ops_out         = $opsAbs
          digest          = ($dailyDigestPath ?? '')
          statepack       = ($statepackPath ?? '')
          statepack_out   = $statepackOutAbs
          casepack_out    = $casepackOutAbs
          supportpack_out = $supportpackOutAbs
        }

        if (-not $countsObj) {
          $cqAfter = Get-ContentQueueCounts -CsvPath $contentCsvPath
          $casepackAfter = Get-CasepackCount -Dir $casepackDir
          $countsNotes = @()
          $countsObj = [pscustomobject]@{
            ingested  = [int][Math]::Max($cqAfter.total - $cqCountsBefore.total, 0)
            queued    = [int]$cqAfter.new
            built     = [int][Math]::Max($cqAfter.built - $cqCountsBefore.built, 0)
            casepacks = [int][Math]::Max($casepackAfter - $casepackCountBefore, 0)
            notes     = $countsNotes
          }
          if ($countsObj.ingested -le 0) { $countsObj.notes += 'ingest: no new inputs found' }
          if ($countsObj.built -le 0) { $countsObj.notes += 'content_build: no items built' }
        }

        if (-not $countsObj) {
          $countsObj = [pscustomobject]@{
            ingested  = 0
            queued    = 0
            built     = 0
            casepacks = 0
            notes     = @('counts missing (fallback)')
          }
        }

        $summary = [pscustomobject]@{
          autopilot_version = 1
          status            = $status
          timestamp         = $stamp
          date              = $dateStr
          run_id            = $runId
          started_at        = $stamp
          finished_at       = $finishedAt.ToString('o')
          failure_step      = ($failureStep ?? '')
          failure_message   = ($failureMessage ?? '')
          failure_command   = ($failureCommand ?? '')
          counts            = $countsObj
          verify_ran        = [bool]$verifyRan
          verify_ok         = [bool]$verifyOk
          daily_ran         = [bool]$dailyRan
          daily_ok          = [bool]$dailyOk
          statepack_ran     = [bool]$statepackRan
          statepack_ok      = [bool]$statepackOk
          run_dir           = & $mask $autopilotDir
          log_path          = & $mask $logPath
          steps             = $stepsList
          artifacts         = @($artifacts | ForEach-Object {
              [pscustomobject]@{
                kind       = $_.kind
                path       = (& $mask $_.path)
                bytes      = $_.bytes
                last_write = $_.last_write
              }
            })
          paths             = [pscustomobject]@{
            repo_root       = (& $mask $RepoRoot)
            vo3lkr_home     = (& $mask ($autoHome ?? ''))
            out             = (& $mask $outAbs)
            output          = (& $mask $outputAbs)
            exports         = (& $mask $exportsAbs)
            ssot_root       = (& $mask $ssotAbs)
            config          = (& $mask $configAbs)
            template        = (& $mask $templateAbs)
            templates       = (& $mask $templatesAbs)
            daily_dir       = (& $mask $dailyFolder)
            preflight_out   = (& $mask $preflightAbs)
            ops_out         = (& $mask $opsAbs)
            digest          = (& $mask ($dailyDigestPath ?? ''))
            statepack       = (& $mask ($statepackPath ?? ''))
            statepack_out   = (& $mask $statepackOutAbs)
            casepack_out    = (& $mask $casepackOutAbs)
            supportpack_out = (& $mask $supportpackOutAbs)
          }
          paths_exists      = $pathsExists
          paths_ensured     = $pathsEnsured
          exit_codes        = [pscustomobject]@{
            verify    = $verifyExit
            daily     = $dailyExit
            statepack = $statepackExit
            autopilot = $exitCode
            errors    = $errorsList.Count
          }
          config            = [pscustomobject]@{
            ensured = ($cfgEnsure?.ensured ?? $false)
            action  = ($cfgEnsure?.action ?? '')
          }
          duration_seconds  = [Math]::Round(($finishedAt - $startedAt).TotalSeconds, 3)
        }

        if ($summary.status -eq 'fail') {
          if (-not $summary.failure_step) { $summary.failure_step = 'unknown' }
          if (-not $summary.failure_message) { $summary.failure_message = 'unknown error' }
          if (-not $summary.failure_command) { $summary.failure_command = '(unknown)' }
          if (-not ($summary.counts.PSObject.Properties.Name -contains 'errors')) {
            $summary.counts | Add-Member -NotePropertyName errors -NotePropertyValue ([int]$errorsList.Count) -Force
          }
        }

        # Finalize counts for summary
        $cqAfterFinal = Get-ContentQueueCounts -CsvPath $contentCsvPath
        $casepackAfterFinal = Get-CasepackCount -Dir $casepackDir
        $summary.counts = [pscustomobject]@{
          ingested        = [int][Math]::Max($cqAfterFinal.total - $cqCountsBefore.total, 0)
          ingested_count  = $null
          queued          = [int]$cqAfterFinal.new
          queued_count    = $null
          built           = [int][Math]::Max($cqAfterFinal.built - $cqCountsBefore.built, 0)
          built_count     = $null
          casepacks       = [int][Math]::Max($casepackAfterFinal - $casepackCountBefore, 0)
          casepacks_count = $null
          errors          = [int]$errorsList.Count
          notes           = @()
        }
        $summary.counts.ingested_count = $summary.counts.ingested
        $summary.counts.queued_count = $summary.counts.queued
        $summary.counts.built_count = $summary.counts.built
        $summary.counts.casepacks_count = $summary.counts.casepacks
        if ($summary.counts.ingested -le 0) { $summary.counts.notes += 'ingest: no new inputs found' }
        if ($summary.counts.built -le 0) { $summary.counts.notes += 'content_build: no items built' }

        $summary | Add-Member -NotePropertyName reason_code -NotePropertyValue 'OK' -Force
        if ($summary.counts.ingested -le 0 -and $summary.counts.built -le 0 -and $summary.counts.casepacks -le 0) {
          $summary.reason_code = 'NO_INPUTS'
        }

        # work_done flag: true if any core action produced output
        $summary | Add-Member -NotePropertyName work_done -NotePropertyValue ($summary.counts.ingested -gt 0 -or $summary.counts.built -gt 0 -or $summary.counts.casepacks -gt 0) -Force

        # Ensure mandatory fields are present even if earlier logic skipped
        if (-not $summary.run_id) { $summary | Add-Member -NotePropertyName run_id -NotePropertyValue $runId -Force }
        if (-not $summary.started_at) { $summary | Add-Member -NotePropertyName started_at -NotePropertyValue $stamp -Force }
        if (-not $summary.finished_at) { $summary | Add-Member -NotePropertyName finished_at -NotePropertyValue $finishedAt.ToString('o') -Force }
        if (-not $summary.counts) {
          $summary.counts = [pscustomobject]@{
            ingested        = 0
            ingested_count  = 0
            queued          = 0
            queued_count    = 0
            built           = 0
            built_count     = 0
            casepacks       = 0
            casepacks_count = 0
            errors          = [int]$errorsList.Count
            notes           = @('counts missing (fallback)')
          }
        }

        # --- Canonical summary write ---
        $finishedAt = Get-Date
        $ingested_count = $summary.counts.ingested_count
        $queued_count = $summary.counts.queued_count
        $built_count = $summary.counts.built_count
        $casepacks_count = $summary.counts.casepacks_count
        $errors_count = $summary.counts.errors

        $counts = @{
          ingested_count  = $ingested_count
          queued_count    = $queued_count
          built_count     = $built_count
          casepacks_count = $casepacks_count
          errors_count    = $errors_count
        }

        $stepsCanon = @()
        foreach ($st in $stepsList) {
          $stepsCanon += @{
            name       = $st.name
            status     = $st.status
            duration_s = $st.duration_s
            exit_code  = $st.exit_code
            notes      = $st.notes
          }
        }

        $summaryObj = New-CanonicalAutopilotSummary `
          -RepoRoot $RepoRoot `
          -RunDir   $autopilotDir `
          -StartedAt $startedAt `
          -FinishedAt $finishedAt `
          -Steps    $stepsCanon `
          -Counts   $counts `
          -Status   $status `
          -Outputs  $outputsRef.Value `
          -FailureStep $summary.failure_step `
          -FailureMessage $summary.failure_message `
          -FailureCommand $summary.failure_command

        if ($summaryObj) {
          $summaryObj.paths = $pathsObj
          $summaryObj.paths_exists = $pathsExists
          $summaryObj.paths_ensured = $pathsEnsured
        }

        $summaryJson = ($summaryObj | ConvertTo-Json -Depth 30)
        $summaryPath = Join-Path $RepoRoot ("output\AUTOPILOT_SUMMARY_{0}.json" -f $summaryObj.run_id)
        Set-Content -Encoding UTF8 -Path (Join-Path $RepoRoot "output\AUTOPILOT_SUMMARY.json") -Value $summaryJson
        Set-Content -Encoding UTF8 -Path $summaryPath -Value $summaryJson

        $mdPath = Join-Path $RepoRoot ("output\AUTOPILOT_SUMMARY_{0}.md" -f $summaryObj.run_id)
        @"
# AUTOPILOT SUMMARY

run_id: $($summaryObj.run_id)
status: $($summaryObj.status)
reason_code: $($summaryObj.reason_code)
work_done: $($summaryObj.work_done)

counts:
- ingested:  $($summaryObj.counts.ingested_count)
- queued:    $($summaryObj.counts.queued_count)
- built:     $($summaryObj.counts.built_count)
- casepacks: $($summaryObj.counts.casepacks_count)
- errors:    $($summaryObj.counts.errors_count)
"@ | Set-Content -Encoding UTF8 $mdPath

        # keep a copy in the run folder
        try { Set-Content -LiteralPath (Join-Path $autopilotDir 'AUTOPILOT_SUMMARY.json') -Value $summaryJson -Encoding utf8 } catch { }

        # Append run history
        try {
          $countsForRegister = [pscustomobject]@{
            ingested_count  = $summaryObj.counts.ingested_count
            queued_count    = $summaryObj.counts.queued_count
            built_count     = $summaryObj.counts.built_count
            casepacks_count = $summaryObj.counts.casepacks_count
            errors_count    = $summaryObj.counts.errors_count
          }
          Write-AutopilotRunRow -RepoRoot $RepoRoot -RunId $summaryObj.run_id -Timestamp $summaryObj.finished_at -Counts $countsForRegister -ReasonCode $summaryObj.reason_code -WorkDone $summaryObj.work_done -SummaryPath $summaryPath | Out-Null
        }
        catch {
          Write-Host "[WARN] Failed to append autopilot_runs.csv: $($_.Exception.Message)" -ForegroundColor Yellow
        }

        $summaryPath = ($written?.json_ts ?? '')
        if (-not $summaryPath) {
          try {
            $outDir = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output'))
            $latest = Get-ChildItem -LiteralPath $outDir -Filter 'AUTOPILOT_SUMMARY_*.json' -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime | Select-Object -Last 1
            if ($latest) { $summaryPath = $latest.FullName }
          }
          catch {
            # ignore
          }
        }

        $statepackPretty = '(not requested)'
        if ($flags.build_statepack) {
          $statepackPretty = if ($statepackPath) { $statepackPath } else { '(failed)' }
        }

        $dailyPretty = if ($SkipDaily) {
          'skipped'
        }
        elseif (-not $dailyRan) {
          'not run'
        }
        elseif ($dailyOk) {
          'ok'
        }
        else {
          'fail'
        }

        $verifyPretty = if ($Verify) {
          if ($SkipVerify) {
            'skipped'
          }
          elseif (-not $verifyRan) {
            'not run'
          }
          elseif ($verifyOk) {
            'ok'
          }
          else {
            'fail'
          }
        }
        else {
          'not requested'
        }

        Write-Host ""
        Write-Host "=== AUTOPILOT RESULT ===" -ForegroundColor Cyan
        Write-Host ("Autopilot: {0}" -f ($status.ToUpperInvariant())) -ForegroundColor Cyan
        Write-Host ("Verify:    {0}" -f $verifyPretty) -ForegroundColor Cyan
        Write-Host ("Daily:     {0}" -f $dailyPretty) -ForegroundColor Cyan
        Write-Host ("Digest:    {0}" -f ($dailyDigestPath ?? '')) -ForegroundColor Cyan
        Write-Host ("Summary:   {0}" -f ($summaryPath ?? '')) -ForegroundColor Cyan
        Write-Host ("Statepack: {0}" -f $statepackPretty) -ForegroundColor Cyan

        if ($exitCode -ne 0) {
          Write-Host ("Failure:   {0}: {1}" -f ($failureStep ?? ''), ($failureMessage ?? '')) -ForegroundColor Yellow
        }

        if ($Json) {
          try {
            Write-Output ($summary | ConvertTo-Json -Depth 30 -Compress)
          }
          catch {
            Write-Output "{}"
          }
        }

        if ($exitCode -ne 0) {
          exit $exitCode
        }
        exit 0
      }
      finally {
        if (Test-Path $lockFile) { Remove-Item $lockFile -Force }
      }
    }
    finally {
      $finishedAt = Get-Date
      $status = if ($exitCode -eq 0) { 'ok' } else { 'fail' }

      $outAbs = $paths?.out_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'out'))
      $ssotAbs = $paths?.ssot_root_abs ?? [System.IO.Path]::GetFullPath((Join-Path $autoHome '01_SYSTEM'))
      $configAbs = $paths?.config_abs ?? [System.IO.Path]::GetFullPath((Join-Path $autoHome '01_SYSTEM\config\autopilot.json'))
      $templateAbs = $paths?.template_abs ?? [System.IO.Path]::GetFullPath((Join-Path $autoHome '01_SYSTEM\base\CONNECTOR_CONFIG.template.json'))
      $statepackOutAbs = $paths?.statepack_out_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'exports'))
      $dailyFolder = $paths?.daily_dir_abs ?? [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output\daily'))
      $dailyDigestPath = $paths?.digest_abs ?? ($dailyDigestPath ?? '')

      $logPath = Join-Path $autopilotDir 'autopilot.log'
      try {
        ($stepsList | ConvertTo-Json -Depth 20) | Set-Content -LiteralPath $logPath -Encoding utf8
      }
      catch { }

      $mask = { param($p) Mask-PathForSummary -RepoRoot $RepoRoot -Path $p -DebugPaths:$debugPaths }

      # Ensure key output folders exist (fail-soft)
      foreach ($d in @($outAbs, $statepackOutAbs)) {
        if ($d) { New-DirectoryIfMissing -Path $d }
      }
      if (-not $SkipDaily) {
        foreach ($d in @($dailyFolder, $dailyDigestPath)) {
          if ($d) { New-DirectoryIfMissing -Path $d }
        }
      }

      if (-not $summaryObj) {
        $counts = @{
          ingested_count  = 0
          queued_count    = 0
          built_count     = 0
          casepacks_count = 0
          errors_count    = $errorsList.Count
        }
        $stepsCanon = @()
        foreach ($st in $stepsList) {
          $stepsCanon += @{
            name       = $st.name
            status     = $st.status
            duration_s = $st.duration_s
            exit_code  = $st.exit_code
            notes      = $st.notes
          }
        }
        $summaryObj = New-CanonicalAutopilotSummary `
          -RepoRoot $RepoRoot `
          -RunDir   $autopilotDir `
          -StartedAt $startedAt `
          -FinishedAt (Get-Date) `
          -Steps $stepsCanon `
          -Counts $counts `
          -Status $status `
          -FailureStep $failureStep `
          -FailureMessage $failureMessage `
          -FailureCommand $failureCommand

        if ($summaryObj) {
          $summaryObj | Add-Member -NotePropertyName paths -NotePropertyValue $pathsObj -Force
          $summaryObj | Add-Member -NotePropertyName paths_exists -NotePropertyValue $pathsExists -Force
          $summaryObj | Add-Member -NotePropertyName paths_ensured -NotePropertyValue $pathsEnsured -Force
        }
      }

      $summaryPath = Join-Path $RepoRoot ("output\AUTOPILOT_SUMMARY_{0}.json" -f $summaryObj.run_id)

      try {
        $summaryJson = ($summaryObj | ConvertTo-Json -Depth 30)
        $summaryLatest = Join-Path $RepoRoot "output\AUTOPILOT_SUMMARY.json"
        Set-Content -Encoding UTF8 -Path $summaryLatest -Value $summaryJson
        Set-Content -Encoding UTF8 -Path $summaryPath -Value $summaryJson
      }
      catch {
        Write-Host "[WARN] Failed to write AUTOPILOT_SUMMARY: $($_.Exception.Message)" -ForegroundColor Yellow
      }

      $statepackPretty = '(not requested)'
      if ($flags.build_statepack) {
        $statepackPretty = if ($statepackPath) { $statepackPath } else { '(failed)' }
      }

      $dailyPretty = if ($SkipDaily) {
        'skipped'
      }
      elseif (-not $dailyRan) {
        'not run'
      }
      elseif ($dailyOk) {
        'ok'
      }
      else {
        'fail'
      }

      $verifyPretty = if ($Verify) {
        if ($SkipVerify) {
          'skipped'
        }
        elseif (-not $verifyRan) {
          'not run'
        }
        elseif ($verifyOk) {
          'ok'
        }
        else {
          'fail'
        }
      }
      else {
        'not requested'
      }

      Write-Host ""
      Write-Host "=== AUTOPILOT RESULT ===" -ForegroundColor Cyan
      Write-Host ("Autopilot: {0}" -f ($status.ToUpperInvariant())) -ForegroundColor Cyan
      Write-Host ("Verify:    {0}" -f $verifyPretty) -ForegroundColor Cyan
      Write-Host ("Daily:     {0}" -f $dailyPretty) -ForegroundColor Cyan
      Write-Host ("Digest:    {0}" -f ($dailyDigestPath ?? '')) -ForegroundColor Cyan
      Write-Host ("Summary:   {0}" -f ($summaryPath ?? '')) -ForegroundColor Cyan

      # Append run history (SSOT)
      $ssotRoot = Join-Path $RepoRoot "01_SYSTEM"
      $regDir = Join-Path $ssotRoot "registers"
      New-Item -ItemType Directory -Force -Path $regDir | Out-Null

      $runCsv = Join-Path $regDir "autopilot_runs.csv"
      if (-not (Test-Path $runCsv)) {
        "run_id,started_at,finished_at,status,reason_code,work_done,ingested_count,queued_count,built_count,casepacks_count,errors_count,summary_json_rel,notes" |
        Set-Content -Encoding UTF8 $runCsv
      }

      # Strictly relative summary path (already normalized in summaryObj)
      $notes = ""
      if ($summaryObj.reason_code -eq "NO_INPUTS") { $notes = "no new inputs found" }

      $line = @(
        $summaryObj.run_id,
        $summaryObj.started_at,
        $summaryObj.finished_at,
        $summaryObj.status,
        $summaryObj.reason_code,
        $summaryObj.work_done,
        $summaryObj.counts.ingested_count,
        $summaryObj.counts.queued_count,
        $summaryObj.counts.built_count,
        $summaryObj.counts.casepacks_count,
        $summaryObj.counts.errors_count,
        $summaryObj.summary_json_rel,
        $notes
      ) -join ","

      Add-Content -Encoding UTF8 -Path $runCsv -Value $line
      Write-Host ("Statepack: {0}" -f $statepackPretty) -ForegroundColor Cyan

      $statepackLine = ($statepackPath ?? '')
      $casepackLine = ($casepackPath ?? '')
      $dailyLine = ($dailyDigestPath ?? '')
      if (-not $summaryPath) { $summaryPath = '' }
      # --- Export map (internal): env var name -> resolved path ---
      $envMap = @{
        'STATEPACK_PATH' = ($statepackPath ?? '')
        'CASEPACK_PATH'  = ($casepackPath ?? '')
      }
      $autoOk = ($exitCode -eq 0)
      Write-Host ("AUTOPILOT_OK={0}" -f $autoOk)
      Write-Host ("AUTOPILOT_SUMMARY_PATH={0}" -f $summaryPath)
      Write-Host ("STATEPACK_PATH={0}" -f $statepackLine)
      Write-Host ("CASEPACK_PATH={0}" -f $casepackLine)
      Write-Host ("DAILY_REPORT_PATH={0}" -f $dailyLine)

      if ($exitCode -ne 0) {
        Write-Host ("Failure:   {0}: {1}" -f ($failureStep ?? ''), ($failureMessage ?? '')) -ForegroundColor Yellow
      }

      if ($Json) {
        try {
          Write-Output ($summary | ConvertTo-Json -Depth 30 -Compress)
        }
        catch {
          Write-Output "{}"
        }
      }
    }

    if ($exitCode -ne 0) {
      exit $exitCode
    }
    exit 0
  }
  'automations-manager-once' {
    Invoke-AutomationsManagerOnce -RepoRoot $RepoRoot
  }
  'automations-manager:install' {
    Invoke-AutomationsManagerInstall -RepoRoot $RepoRoot
  }
  'automations-manager:install-safe' {
    Invoke-AutomationsManagerInstall -RepoRoot $RepoRoot
  }
  'automations-manager:install-active' {
    Invoke-AutomationsManagerInstall -RepoRoot $RepoRoot -EnableActiveRun
  }
  'automations-manager:up-safe' {
    Invoke-AutomationsManagerUpSafe -RepoRoot $RepoRoot
  }
  'automations-manager:up-active' {
    Invoke-AutomationsManagerUpActive -RepoRoot $RepoRoot
  }
  'automations-manager:down' {
    Invoke-AutomationsManagerDown -RepoRoot $RepoRoot
  }
  'automations-manager:uninstall' {
    Invoke-AutomationsManagerUninstall -RepoRoot $RepoRoot -Force:$Force -CI:$CI
  }
  'automations-manager:status' {
    Invoke-AutomationsManagerStatus -RepoRoot $RepoRoot
  }
  'automations-manager:status-admin' {
    Invoke-AutomationsManagerStatusAdmin -RepoRoot $RepoRoot
  }
  'automations-manager:status-json' {
    Invoke-AutomationsManagerStatusJson -RepoRoot $RepoRoot
  }
  'automations-manager:status-prometheus' {
    Invoke-AutomationsManagerStatusPrometheus -RepoRoot $RepoRoot
  }
  'automations-manager:snapshot' {
    Invoke-AutomationsManagerSnapshot -RepoRoot $RepoRoot
  }
  'automations-manager:gate' {
    Invoke-AutomationsManagerGate -RepoRoot $RepoRoot
  }
  'automations-manager:doctor' {
    Invoke-AutomationsManagerDoctor -RepoRoot $RepoRoot
  }
  'automations-manager:run-now' {
    Invoke-AutomationsManagerRunNow -RepoRoot $RepoRoot
  }
  'automations-manager:pause' {
    Invoke-AutomationsManagerPause -RepoRoot $RepoRoot
  }
  'automations-manager:resume' {
    Invoke-AutomationsManagerResume -RepoRoot $RepoRoot
  }
  'automations-manager:broker-start' {
    Invoke-AutomationsManagerBrokerStart -RepoRoot $RepoRoot
  }
  'automations-manager:broker-stop' {
    Invoke-AutomationsManagerBrokerStop -RepoRoot $RepoRoot
  }
  'automations-manager:broker-status' {
    Invoke-AutomationsManagerBrokerStatus -RepoRoot $RepoRoot
  }
  'automations-manager:broker-status-prometheus' {
    Invoke-AutomationsManagerBrokerStatusPrometheus -RepoRoot $RepoRoot
  }
  'automations-manager:broker-smoke' {
    Invoke-AutomationsManagerBrokerSmoke -RepoRoot $RepoRoot
  }
  'paths' {
    Write-Host "=== VO3LK3R PATHS ===" -ForegroundColor Cyan
    Write-Host "RepoRoot:   $RepoRoot" -ForegroundColor Cyan
    Write-Host "Detected:   $($DetectedVo3lkrRoot ?? '<none>')" -ForegroundColor Cyan
    Write-Host "Vo3lkrRoot: $Vo3lkrRoot" -ForegroundColor Cyan

    if ($DetectedVo3lkrRoot) {
      Write-Host "Mode:       detected <Vo3lk3r> root (repo under 02_PROJECTS)" -ForegroundColor Green
    }
    else {
      Write-Host "Mode:       fallback (local Vo3lk3r folder)" -ForegroundColor Yellow
    }
  }
  'cleanup' {
    Invoke-Vo3lkrCleanup -RepoRoot $RepoRoot `
      -Plan:$Plan `
      -IUnderstand:$IUnderstand `
      -IncludeVenv:$IncludeVenv `
      -IncludeNodeModules:$IncludeNodeModules `
      -IncludeReports:$IncludeReports `
      -IncludeOutput:$IncludeOutput
  }
  'help' {
    Write-Host "vo3lkr.ps1" -ForegroundColor Cyan
    Write-Host "Usage:" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 audit" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 bootstrap [-Overwrite]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 verify [-CI] [-StrictGate] [-SkipVenv|-SkipDeps|-SkipCompile|-SkipTests|-SkipAudit|-SkipStatepack] [-Input data/input.txt] [-Out output] [-StatepackOut exports] [-StatepackPrefix VO3LK3R_STATEPACK]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 autopilot [-Verify] [-SkipVerify] [-SkipDaily] [-Statepack] [-SkipStatepack] [-Date YYYY-MM-DD] [-Config <path>] [-SsoTRoot <path>] [-Out <path>] [-Reprocess] [-Limit <n>] [-Only <msg_id>] [-NoDigest] [-Json]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager-once" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:install" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:install-safe" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:install-active" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:up-safe" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:up-active" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:down" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:uninstall [-Force]  # requires confirmation; -Force skips prompt" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:status" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:status-admin" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:status-json" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:status-prometheus" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:snapshot" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:gate" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:doctor" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:run-now" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:pause" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:resume" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:broker-start" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:broker-stop" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:broker-status" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:broker-status-prometheus" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 automations-manager:broker-smoke" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 paths" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 cleanup [-Plan] [-IUnderstand] [-IncludeOutput] [-IncludeReports] [-IncludeVenv] [-IncludeNodeModules]" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 doctor" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 doctor:install  # Setup Doctor to run at logon" -ForegroundColor Cyan
    Write-Host "  pwsh ./vo3lkr.ps1 meta:governor  # Run Meta Governor demo (venv auto-setup)" -ForegroundColor Cyan
  }
  'doctor' {
    $doctorSummaryPath = Join-Path $RepoRoot 'output/DOCTOR_SUMMARY.json'
    $debugPaths = $env:VO3LK3R_DEBUG_PATHS -eq '1'
    $checks = @()
    $status = 'ok'

    function Add-DoctorCheck {
      param([string]$Name, [string]$State, [string]$Message)
      $Script:checks += [pscustomobject]@{ name = $Name; status = $State; message = $Message }
      if ($State -eq 'fail') {
        $Script:status = 'fail'
        Write-Host "  [FAIL] $Name : $Message" -ForegroundColor Red
      }
      elseif ($State -eq 'warn') {
        Write-Host "  [WARN] $Name : $Message" -ForegroundColor Yellow
      }
    }

    # a) venv + python
    try {
      $venvPy = Get-VenvPythonPath -RepoRoot $RepoRoot
      if (-not (Test-Path -LiteralPath $venvPy)) {
        Add-DoctorCheck 'venv' 'fail' "Repo-local venv python missing: $venvPy"
      }
      else {
        $out = & $venvPy '-c' "import sys; print('python_ok', sys.version.split()[0])"
        if ($LASTEXITCODE -ne 0) {
          Add-DoctorCheck 'venv' 'fail' "Repo-local venv python not runnable (exit $LASTEXITCODE)"
        }
        else {
          Add-DoctorCheck 'venv' 'ok' ("{0}" -f ($out -join ' ').Trim())

          # a.2) Extended Setup Checks (src.setup_check)
          try {
            Write-Host "  -> Running extended setup checks..." -ForegroundColor DarkGray
            # Run src.setup_check --json
            # Note: we capture stdout for JSON, ignoring stderr (logs suppressed in script anyway)
            $jsonLines = & $venvPy -m src.setup_check --json
            $exitCode = $LASTEXITCODE

            # Join lines to form a single JSON string
            $jsonStr = $jsonLines -join "`n"

            # Parse JSON
            try {
              $res = $jsonStr | ConvertFrom-Json

              # Add checks
              # src.setup_check returns checks as object: { "name": "OK|FAIL|ERROR:...", ... }
              # We iterate over the properties
              $props = $res.checks | Get-Member -MemberType NoteProperty
              foreach ($prop in $props) {
                $cName = $prop.Name
                $cVal = $res.checks.($cName)
                $cStatus = if ($cVal -eq 'OK') { 'ok' } else { 'fail' }
                Add-DoctorCheck ("py_" + $cName) $cStatus $cVal
              }
            }
            catch {
              Add-DoctorCheck 'setup_check_json' 'fail' "Failed to parse JSON output from src.setup_check"
              if ($debugPaths) { Write-Host $jsonStr -ForegroundColor DarkGray }
            }
          }
          catch {
            Add-DoctorCheck 'setup_check_run' 'fail' "Failed to run src.setup_check: $_"
          }
        }
      }
    }
    catch {
      Add-DoctorCheck 'venv' 'fail' $_.Exception.Message
    }

    # b) legacy refs scan
    $legacyFiles = @(
      (Join-Path $RepoRoot 'vo3lkr.ps1'),
      (Join-Path $RepoRoot 'tools')
    )
    $legacyFiles += Get-ChildItem -LiteralPath (Join-Path $RepoRoot '.vscode') -Filter 'tasks.json' -ErrorAction SilentlyContinue
    $legacyFiles += Get-ChildItem -LiteralPath (Join-Path $RepoRoot '.github\workflows') -Filter '*.yml' -ErrorAction SilentlyContinue
    $legacyTargets = @()
    foreach ($f in $legacyFiles) {
      if ($f -is [System.IO.FileSystemInfo]) { $legacyTargets += $f.FullName }
      elseif (Test-Path -LiteralPath $f) {
        $legacyTargets += Get-ChildItem -LiteralPath $f -Recurse -File -Filter '*.ps1' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
      }
    }
    $legacyHits = @()
    if ($legacyTargets.Count -gt 0) {
      $legacyPatterns = @(
        ("src/" + "statepack" + ".py"),
        ("src/" + "verify" + ".py")
      )
      $legacyHits = Select-String -LiteralPath $legacyTargets -SimpleMatch -Pattern $legacyPatterns -ErrorAction SilentlyContinue
    }
    if ($legacyHits.Count -gt 0) {
      $paths = $legacyHits | ForEach-Object { "{0}:{1}" -f $_.Path, $_.LineNumber }
      Add-DoctorCheck 'legacy_refs' 'fail' ("Legacy references found: {0}" -f ($paths -join '; '))
    }
    else {
      Add-DoctorCheck 'legacy_refs' 'ok' "No legacy references found"
    }

    # c) repo root exists
    if (-not (Test-Path -LiteralPath $RepoRoot)) {
      Add-DoctorCheck 'repo_root' 'fail' "RepoRoot missing: $RepoRoot"
    }
    else {
      Add-DoctorCheck 'repo_root' 'ok' (Mask-PathForSummary -RepoRoot $RepoRoot -Path $RepoRoot -DebugPaths:$debugPaths)
    }

    # d) required runtime folders
    foreach ($dirName in @('out', 'output', 'exports')) {
      $path = Join-Path $RepoRoot $dirName
      if (-not (Test-Path -LiteralPath $path)) {
        try {
          New-DirectoryIfMissing -Path $path
          Add-DoctorCheck "dir_$dirName" 'ok' "Created $path"
        }
        catch {
          Add-DoctorCheck "dir_$dirName" 'fail' ("Failed to create {0}: {1}" -f $path, ($_.Exception.Message))
        }
      }
      else {
        Add-DoctorCheck "dir_$dirName" 'ok' "Exists: $path"
      }
    }

    # e) SSOT registers + schemas
    $ssotRoot = Join-Path $RepoRoot '01_SYSTEM'
    $regRoot = Join-Path $ssotRoot 'registers'
    $schemaRoot = Join-Path $ssotRoot 'schemas'
    $missing = @()
    foreach ($reg in $FolderSpec.Registers) {
      $csv = Join-Path $regRoot ("{0}.csv" -f $reg.Name)
      $schema = Join-Path $schemaRoot ("{0}.schema.json" -f $reg.Name)
      if (-not (Test-Path -LiteralPath $csv)) { $missing += $csv }
      if (-not (Test-Path -LiteralPath $schema)) { $missing += $schema }
    }
    if ($missing.Count -gt 0) {
      Add-DoctorCheck 'ssot' 'fail' ("Missing SSOT files: {0}" -f (($missing | ForEach-Object { Mask-PathForSummary -RepoRoot $RepoRoot -Path $_ -DebugPaths:$debugPaths }) -join '; '))
    }
    else {
      Add-DoctorCheck 'ssot' 'ok' 'Registers and schemas present'
    }

    # f) connector config + inbox roots
    $cfgTemplate = Join-Path $RepoRoot '01_SYSTEM/base/CONNECTOR_CONFIG.template.json'
    $cfgReal = Join-Path $RepoRoot '01_SYSTEM/base/CONNECTOR_CONFIG.json'
    if (-not (Test-Path -LiteralPath $cfgTemplate)) {
      Add-DoctorCheck 'connector_template' 'warn' "Template missing: $cfgTemplate"
    }
    elseif (-not (Test-Path -LiteralPath $cfgReal)) {
      Add-DoctorCheck 'connector_config' 'fail' "CONNECTOR_CONFIG.json missing (copy template): $cfgReal"
    }
    else {
      Add-DoctorCheck 'connector_config' 'ok' (Mask-PathForSummary -RepoRoot $RepoRoot -Path $cfgReal -DebugPaths:$debugPaths)
    }

    foreach ($dirName in @('data/inbox/telegram_export', 'data/inbox/eml')) {
      $path = Join-Path $RepoRoot $dirName
      if (-not (Test-Path -LiteralPath $path)) {
        try {
          New-DirectoryIfMissing -Path $path
          Add-DoctorCheck "inbox_$dirName" 'ok' "Created $path"
        }
        catch {
          Add-DoctorCheck "inbox_$dirName" 'fail' ("Failed to create {0}: {1}" -f $path, ($_.Exception.Message))
        }
      }
      else {
        Add-DoctorCheck "inbox_$dirName" 'ok' "Exists: $path"
      }
    }

    # g) automations manager pilot health
    $managerRoot = Join-Path $RepoRoot 'tools/ai_automations_manager'
    $managerConfig = Join-Path $managerRoot 'config/automations.yaml'
    if (-not (Test-Path -LiteralPath $managerRoot)) {
      Add-DoctorCheck 'automations_manager_root' 'warn' "Optional pilot not installed: $managerRoot"
    }
    else {
      Add-DoctorCheck 'automations_manager_root' 'ok' (Mask-PathForSummary -RepoRoot $RepoRoot -Path $managerRoot -DebugPaths:$debugPaths)
      if (-not (Test-Path -LiteralPath $managerConfig)) {
        Add-DoctorCheck 'automations_manager_config' 'fail' "Missing config: $managerConfig"
      }
      else {
        Add-DoctorCheck 'automations_manager_config' 'ok' (Mask-PathForSummary -RepoRoot $RepoRoot -Path $managerConfig -DebugPaths:$debugPaths)
      }

      if (Test-Path -LiteralPath $venvPy) {
        Push-Location $managerRoot
        try {
          & $venvPy '-m' 'src.automation_manager.main' '--help' *> $null
          if ($LASTEXITCODE -eq 0) {
            Add-DoctorCheck 'automations_manager_cli' 'ok' 'CLI entrypoint is runnable'
          }
          else {
            Add-DoctorCheck 'automations_manager_cli' 'fail' "CLI healthcheck failed (exit $LASTEXITCODE)"
          }
        }
        catch {
          Add-DoctorCheck 'automations_manager_cli' 'fail' ("CLI healthcheck exception: {0}" -f $_.Exception.Message)
        }
        finally {
          Pop-Location
        }
      }
      else {
        Add-DoctorCheck 'automations_manager_cli' 'fail' "venv python missing for CLI check: $venvPy"
      }
    }

    # h) broker status (warn-only by default) + optional smoke
    $brokerStatusScript = Join-Path $RepoRoot 'tools/automation_starter_broker/scripts/status_broker.ps1'
    $brokerSmokeRequested = ($env:VO3LKR_DOCTOR_BROKER_SMOKE ?? '').Trim() -in @('1', 'true', 'TRUE', 'on', 'ON')
    if (Test-Path -LiteralPath $brokerStatusScript) {
      try {
        $brokerStatusRaw = & pwsh -NoProfile -ExecutionPolicy Bypass -File $brokerStatusScript
        if ($LASTEXITCODE -eq 0 -and $brokerStatusRaw) {
          $brokerStatusObj = (($brokerStatusRaw -join "`n") | ConvertFrom-Json)
          $brokerHealthy = [bool]($brokerStatusObj.health_ok -and $brokerStatusObj.pid_running)
          $brokerMsg = ("pid_running={0}, health_ok={1}" -f $brokerStatusObj.pid_running, $brokerStatusObj.health_ok)
          Add-DoctorCheck 'broker_status' $(if ($brokerHealthy) { 'ok' } else { 'warn' }) $brokerMsg
        }
        else {
          Add-DoctorCheck 'broker_status' 'warn' ("status script exit={0}" -f $LASTEXITCODE)
        }
      }
      catch {
        Add-DoctorCheck 'broker_status' 'warn' ("status check exception: {0}" -f $_.Exception.Message)
      }
    }
    else {
      Add-DoctorCheck 'broker_status' 'warn' "Broker status script missing: $brokerStatusScript"
    }

    if ($brokerSmokeRequested) {
      try {
        Invoke-AutomationsManagerBrokerSmoke -RepoRoot $RepoRoot
        Add-DoctorCheck 'broker_smoke' 'ok' 'broker smoke passed'
      }
      catch {
        Add-DoctorCheck 'broker_smoke' 'fail' ("broker smoke failed: {0}" -f $_.Exception.Message)
      }
    }
    else {
      Add-DoctorCheck 'broker_smoke' 'ok' 'skipped (set VO3LKR_DOCTOR_BROKER_SMOKE=1 to enable)'
    }

    # i) full automations manager doctor aggregate
    try {
      $amDoctorStatus = Invoke-AutomationsManagerDoctor -RepoRoot $RepoRoot -NoExit -Quiet
      $amState = if ($amDoctorStatus -eq 'fail') { 'fail' } elseif ($amDoctorStatus -eq 'warn') { 'warn' } else { 'ok' }
      Add-DoctorCheck 'automations_manager_doctor' $amState ("status={0}" -f $amDoctorStatus)
    }
    catch {
      Add-DoctorCheck 'automations_manager_doctor' 'fail' ("execution error: {0}" -f $_.Exception.Message)
    }

    $doctorSummary = [pscustomobject]@{
      timestamp = (Get-Date).ToString('o')
      repo_root = (Mask-PathForSummary -RepoRoot $RepoRoot -Path $RepoRoot -DebugPaths:$debugPaths)
      status    = $status
      checks    = $checks
    }

    $doctorSummary | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $doctorSummaryPath -Encoding utf8
    Write-Host "[INFO] DOCTOR_SUMMARY.json written to $doctorSummaryPath" -ForegroundColor Green
    if ($status -eq 'fail') { exit 2 }
    exit 0
  }
  'doctor:install' {
    Write-Host ""
    Write-Host "==> Installing Vo3lk3r Doctor Logon Task" -ForegroundColor Cyan
    Write-Host ""

    $installerScript = Join-Path $RepoRoot 'tools/install_doctor_task.ps1'
    if (-not (Test-Path -LiteralPath $installerScript)) {
      Write-Host "[ERROR] Installer script not found: $installerScript" -ForegroundColor Red
      exit 1
    }

    try {
      & pwsh -NoProfile -ExecutionPolicy Bypass -File $installerScript
      $installExitCode = $LASTEXITCODE

      Write-Host ""
      if ($installExitCode -eq 0) {
        Write-Host "[OK] Doctor logon automation installed successfully" -ForegroundColor Green
        Write-Host ""
        Write-Host "Next steps:" -ForegroundColor Cyan
        Write-Host "  - Task runs automatically at logon"
        Write-Host "  - Manual run: schtasks /Run /TN Vo3lk3r-Doctor"
        Write-Host "  - Reports: $env:USERPROFILE\Vo3lk3r_Doctor\out\<timestamp>\report.{json,md,html}"
        Write-Host "  - Wrapper: $env:USERPROFILE\Vo3lk3r_Doctor\vo3lkr_doctor.ps1"
        Write-Host ""
      }
      else {
        Write-Host "[WARN] Doctor installation completed with warnings (exit $installExitCode)" -ForegroundColor Yellow
        Write-Host "Check output above for details. Installation may have used fallback (Startup shortcut)." -ForegroundColor Yellow
      }

      exit $installExitCode
    }
    catch {
      Write-Host "[ERROR] Failed to run installer: $($_.Exception.Message)" -ForegroundColor Red
      exit 1
    }
  }
  'meta:governor' {
    Write-Host ""
    Write-Host "==> Running Meta Governor demo (with venv auto-setup)" -ForegroundColor Cyan
    Write-Host ""

    $defaultRoot = "C:\\Users\\$env:USERNAME\\Vo3lk3r\\_meta_governor"
    $metaRoot = if ($env:VO3LK3R_META_GOVERNOR) { $env:VO3LK3R_META_GOVERNOR } else { $defaultRoot }

    if (-not (Test-Path -LiteralPath $metaRoot)) {
      Write-Host "[ERROR] Meta Governor repo not found: $metaRoot" -ForegroundColor Red
      if ($env:VO3LK3R_META_GOVERNOR) {
        Write-Host "VO3LK3R_META_GOVERNOR is set to: $env:VO3LK3R_META_GOVERNOR" -ForegroundColor Yellow
      }
      Write-Host "Set VO3LK3R_META_GOVERNOR to the actual repo path, or clone the repo to $defaultRoot" -ForegroundColor Yellow
      exit 1
    }

    $venvDir = Join-Path $metaRoot '.venv'
    $venvPy = Join-Path $venvDir 'Scripts/python.exe'

    if (-not (Test-Path -LiteralPath $venvPy)) {
      Write-Host "[INFO] Setting up virtualenv for Meta Governor ..." -ForegroundColor Cyan
      $bootstrapPy = $null
      if (Get-Command python -ErrorAction SilentlyContinue) { $bootstrapPy = 'python' }
      elseif (Get-Command py -ErrorAction SilentlyContinue) { $bootstrapPy = 'py' }
      else {
        Write-Host "[ERROR] No Python interpreter found in PATH (need python or py)" -ForegroundColor Red
        exit 1
      }
      Push-Location $metaRoot
      try {
        & $bootstrapPy -m venv $venvDir
        if ($LASTEXITCODE -ne 0) { Write-Host "[ERROR] venv creation failed (exit $LASTEXITCODE)" -ForegroundColor Red; exit 1 }

        if (Test-Path -LiteralPath (Join-Path $metaRoot 'requirements.txt')) {
          & $venvPy -m pip install --upgrade pip
          & $venvPy -m pip install -r (Join-Path $metaRoot 'requirements.txt')
          if ($LASTEXITCODE -ne 0) { Write-Host "[WARN] requirements install returned exit $LASTEXITCODE" -ForegroundColor Yellow }
        }
      }
      finally {
        Pop-Location
      }
    }

    if (-not (Test-Path -LiteralPath $venvPy)) {
      Write-Host "[ERROR] Expected venv python missing: $venvPy" -ForegroundColor Red
      exit 1
    }

    $runner = Join-Path $metaRoot 'src/meta_governor_runner.py'
    $cfg = Join-Path $metaRoot 'meta_governor_config.yaml'
    if (-not (Test-Path -LiteralPath $runner)) { Write-Host "[ERROR] Missing runner: $runner" -ForegroundColor Red; exit 1 }
    if (-not (Test-Path -LiteralPath $cfg)) { Write-Host "[ERROR] Missing config: $cfg" -ForegroundColor Red; exit 1 }

    Push-Location $metaRoot
    try {
      & $venvPy $runner --demo --out .\_out --config $cfg
      $code = $LASTEXITCODE
      if ($code -eq 0) {
        Write-Host "[OK] Meta Governor demo completed" -ForegroundColor Green
      }
      else {
        Write-Host "[WARN] Meta Governor demo exited with code $code" -ForegroundColor Yellow
      }
      exit $code
    }
    finally {
      Pop-Location
    }
  }
}
