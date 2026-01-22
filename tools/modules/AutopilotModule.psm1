
function Resolve-AutopilotHome {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$DetectedVo3lkrRoot
  )

  $envHome = ''
  if ($env:VO3LK3R_HOME) {
    $envHome = $env:VO3LK3R_HOME.Trim()
  }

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
    $default = 'C:\Users\volke\Vo3lk3r'
    if (Test-Path -LiteralPath $default) {
      return (Resolve-Path -LiteralPath $default).Path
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
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [string]$AutopilotHome,
    [string]$Config,
    [string]$SsoTRoot,
    [string]$Out,
    [string]$StatepackOut
  )

  $repoRootFull = [System.IO.Path]::GetFullPath($RepoRoot)

  $outRel = $Out
  $outAbs = if ([System.IO.Path]::IsPathRooted($Out)) {
    [System.IO.Path]::GetFullPath($Out)
  }
  else {
    [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $Out))
  }

  $ssotAbs = $null
  if ($SsoTRoot) {
    $ssotAbs = if ([System.IO.Path]::IsPathRooted($SsoTRoot)) {
      [System.IO.Path]::GetFullPath($SsoTRoot)
    }
    else {
      [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $SsoTRoot))
    }
  }
  elseif ($AutopilotHome) {
    $ssotAbs = [System.IO.Path]::GetFullPath((Join-Path $AutopilotHome '01_SYSTEM'))
  }
  else {
    # repo-safe fallback (ignored by git)
    $ssotAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output\ssot_autopilot'))
  }

  $configAbs = $null
  if ($Config) {
    $configAbs = if ([System.IO.Path]::IsPathRooted($Config)) {
      [System.IO.Path]::GetFullPath($Config)
    }
    else {
      if ($AutopilotHome) {
        [System.IO.Path]::GetFullPath((Join-Path $AutopilotHome $Config))
      }
      else {
        [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $Config))
      }
    }
  }
  elseif ($AutopilotHome) {
    $configAbs = [System.IO.Path]::GetFullPath((Join-Path $AutopilotHome '01_SYSTEM\base\CONNECTOR_CONFIG.json'))
  }
  else {
    $configAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot '01_SYSTEM\base\CONNECTOR_CONFIG.json'))
  }

  $templateAbs = $null
  if ($AutopilotHome) {
    $templateAbs = [System.IO.Path]::GetFullPath((Join-Path $AutopilotHome '01_SYSTEM\base\CONNECTOR_CONFIG.template.json'))
  }
  else {
    $templateAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot '01_SYSTEM\base\CONNECTOR_CONFIG.template.json'))
  }

  # StatepackOut must stay inside repo root; reuse verify rules.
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
    $statepackOutAbs = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $StatepackOut))
  }

  return [pscustomobject]@{
    out_rel           = $outRel
    out_abs           = $outAbs
    ssot_root_abs     = $ssotAbs
    config_abs        = $configAbs
    template_abs      = $templateAbs
    statepack_out_rel = $statepackOutRel
    statepack_out_abs = $statepackOutAbs
  }
}

function Ensure-AutopilotConfig {
  param(
    [Parameter(Mandatory = $true)][string]$ConfigPath,
    [Parameter(Mandatory = $true)][string]$TemplatePath,
    [switch]$DryRun
  )

  if (Test-Path -LiteralPath $ConfigPath) {
    return @{ ensured = $true; action = 'exists'; path = $ConfigPath }
  }

  if (Test-Path -LiteralPath $TemplatePath) {
    try {
      if (-not $DryRun) {
        $destDir = Split-Path -Parent $ConfigPath
        New-DirectoryIfMissing -Path $destDir
        Copy-Item -LiteralPath $TemplatePath -Destination $ConfigPath -Force
        Write-Host "[WRITE] $ConfigPath (copied from template)" -ForegroundColor Green
      }
      else {
        Write-Host "[DRYRUN] Would copy template to $ConfigPath" -ForegroundColor Cyan
      }
      return @{ ensured = $true; action = 'copied_template'; path = $ConfigPath; template = $TemplatePath }
    }
    catch {
      Write-Host "[WARN] Failed to copy template config. Proceeding with builtin defaults." -ForegroundColor Yellow
      Write-Host "       Template: $TemplatePath" -ForegroundColor Yellow
      Write-Host "       Target:   $ConfigPath" -ForegroundColor Yellow
      return @{ ensured = $false; action = 'copy_failed'; path = $ConfigPath; template = $TemplatePath }
    }
  }

  Write-Host "[WARN] Connector config missing; proceeding with builtin defaults." -ForegroundColor Yellow
  Write-Host "       Expected: $ConfigPath" -ForegroundColor Yellow
  Write-Host "       Optional template: $TemplatePath" -ForegroundColor Yellow
  return @{ ensured = $false; action = 'missing'; path = $ConfigPath; template = $TemplatePath }
}

function Invoke-AutopilotStatepack {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$StatepackOutRel,
    [Parameter(Mandatory = $true)][string]$StatepackOutAbs,
    [Parameter(Mandatory = $true)][string]$StatepackPrefix,
    [switch]$DryRun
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

  if (-not $DryRun) {
    New-DirectoryIfMissing -Path $StatepackOutAbs
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $makeZipScript -OutDir $StatepackOutRel -Prefix $StatepackPrefix | Out-Host
    if ($LASTEXITCODE -ne 0) {
      throw "Statepack build failed with exit code: $LASTEXITCODE"
    }
  }
  else {
    Write-Host "[DRYRUN] Would run statepack script: $makeZipScript" -ForegroundColor Cyan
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
      if ($DryRun) { return "DRYRUN_MOCK_ZIP" }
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
    [switch]$DryRun
  )

  if ($DryRun) {
    Write-Host "[DRYRUN] Would write Autopilot Summary to output/" -ForegroundColor Cyan
    return
  }

  $outDir = [System.IO.Path]::GetFullPath((Join-Path $RepoRoot 'output'))
  New-DirectoryIfMissing -Path $outDir

  $jsonPath = Join-Path $outDir 'AUTOPILOT_SUMMARY.json'
  $mdPath = Join-Path $outDir 'AUTOPILOT_SUMMARY.md'

  $json = $Summary | ConvertTo-Json -Depth 30
  Set-Content -LiteralPath $jsonPath -Value $json -Encoding utf8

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
    '',
    '## Exit Codes',
    "- verify: $($Summary.exit_codes.verify)",
    "- daily: $($Summary.exit_codes.daily)",
    "- statepack: $($Summary.exit_codes.statepack)"
  )

  Set-Content -LiteralPath $mdPath -Value ($lines -join "`n") -Encoding utf8
  Write-Host "[OK] Autopilot summary written: $jsonPath" -ForegroundColor Green
  Write-Host "[OK] Autopilot summary written: $mdPath" -ForegroundColor Green
}

function Invoke-Autopilot {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $true)][string]$Vo3lkrRoot,
    [string]$InputPath,
    [string]$Out,
    [string]$StatepackOut,
    [string]$StatepackPrefix,
    [string]$Date,
    [string]$Config,
    [string]$SsoTRoot,
    [switch]$Verify,
    [switch]$SkipVerify,
    [switch]$Statepack,
    [switch]$SkipStatepack,
    [switch]$Reprocess,
    [int]$Limit,
    [string]$Only,
    [switch]$NoDigest,
    [switch]$DryRun,
    [switch]$Daily,
    [switch]$SkipDaily,
    [switch]$Ingest,
    [string[]]$Connectors,
    [switch]$Content,
    [int]$ContentLimit,
    [switch]$ContentNext,
    [switch]$CasePack,
    [string]$CaseId,
    [switch]$ComplianceSnapshot,
    [string]$SnapshotMode,
    [string]$DateFrom,
    [string]$DateTo,
    [string]$SnapshotOut,
    [switch]$BuildStatepack,
    [switch]$BuildSupportpack,
    [switch]$Smoke,
    [switch]$StrictGate,
    [switch]$Json,
    [switch]$Parallel,
    [switch]$PassThru
  )

  $startedAt = Get-Date
  $stamp = $startedAt.ToString('o')

  # Initialize Trace Context if missing
  if (-not $env:TRACEPARENT) {
    $traceId = -join ((1..32) | ForEach-Object { "0123456789abcdef"[(Get-Random -Maximum 16)] })
    $spanId = -join ((1..16) | ForEach-Object { "0123456789abcdef"[(Get-Random -Maximum 16)] })
    $env:TRACEPARENT = "00-${traceId}-${spanId}-01"
    Write-Host "[TRACE] Autopilot Context Initialized: $env:TRACEPARENT" -ForegroundColor DarkGray
  }
  else {
    Write-Host "[TRACE] Autopilot Context Inherited: $env:TRACEPARENT" -ForegroundColor DarkGray
  }

  $verifyRan = $false
  $verifyOk = $false
  $dailyOk = $false
  $statepackRan = $false
  $statepackOk = $false
  $complianceRan = $false
  $complianceOk = $false
  $contentRan = $false
  $contentOk = $false

  $verifyExit = $null
  $dailyExit = $null
  $statepackExit = $null

  $dailyDigestPath = $null
  $statepackPath = $null

  $autoHome = Resolve-AutopilotHome -RepoRoot $RepoRoot -DetectedVo3lkrRoot $Vo3lkrRoot
  $dateStr = Resolve-AutopilotDate -Date $Date

  $effectiveOut = $Out
  if (-not $Out) {
    $effectiveOut = 'output/daily'
  }

  $paths = Resolve-AutopilotPaths -RepoRoot $RepoRoot -AutopilotHome $autoHome -Config $Config -SsoTRoot $SsoTRoot -Out $effectiveOut -StatepackOut $StatepackOut

  if (-not $DryRun) {
    New-DirectoryIfMissing -Path $paths.out_abs
    New-DirectoryIfMissing -Path $paths.ssot_root_abs
    New-DirectoryIfMissing -Path $paths.statepack_out_abs
  }

  $cfgEnsure = Ensure-AutopilotConfig -ConfigPath $paths.config_abs -TemplatePath $paths.template_abs -DryRun:$DryRun

  $venvPython = [System.IO.Path]::GetFullPath((Get-VenvPythonPath -RepoRoot $RepoRoot))
  if (-not (Test-Path -LiteralPath $venvPython)) {
    throw "Repo-local venv python not found: $venvPython. Run: pwsh ./vo3lkr.ps1 verify (or bootstrap)"
  }

  $executionError = $null

  try {
    if ($Verify) {
      $verifyRan = $true
      try {
        $verifyParams = @{
          RepoRoot        = $RepoRoot
          Vo3lkrRoot      = $Vo3lkrRoot
          InputPath       = $InputPath
          Out             = 'output'
          StatepackOut    = $StatepackOut
          StatepackPrefix = $StatepackPrefix
          SkipStatepack   = $true
        }
        if ($DryRun) {
          Write-Host "[DRYRUN] Would run Invoke-Verify" -ForegroundColor Cyan
          $verifyExit = 0
          $verifyOk = $true
        }
        else {
          Invoke-Verify @verifyParams
          $verifyExit = 0
          $verifyOk = $true
        }
      }
      catch {
        $verifyExit = 1
        $verifyOk = $false
        throw
      }
    }

    $dailyArgs = @(
      '-m', 'src.daily',
      '--date', $dateStr,
      '--config', $paths.config_abs,
      '--ssot-root', $paths.ssot_root_abs,
      '--out', $paths.out_abs
    )

    if ($Reprocess) { $dailyArgs += '--reprocess' }
    if ($Limit) { $dailyArgs += @('--limit', "$Limit") }
    if ($Only) { $dailyArgs += @('--only', $Only) }
    if ($NoDigest) { $dailyArgs += '--no-digest' }
    if ($DryRun) { $dailyArgs += '--dry-run' }

    # Unified Task List
    $allTasks = @()

    # 1. Daily Autopilot
    $allTasks += [pscustomobject]@{
      Name    = "Daily Autopilot"
      Exe     = $venvPython
      RawArgs = $dailyArgs
      IsDaily = $true
    }
    $dailyRan = $true

    # 2. Secondary Tasks (Compliance, Content)
    if ($ComplianceSnapshot) {
      $complianceRan = $true
      $compArgs = @()
      if ($SnapshotMode) { $compArgs += '--mode', $SnapshotMode }
      if ($DateFrom) { $compArgs += '--from', $DateFrom }
      if ($DateTo) { $compArgs += '--to', $DateTo }
      if ($SnapshotOut) { $compArgs += '--output', $SnapshotOut }
      $compArgs += '--ssot-root', $paths.ssot_root_abs

      $allTasks += [pscustomobject]@{
        Name       = "Compliance Agent"
        Exe        = $venvPython
        ScriptPath = "$RepoRoot/src/compliance_snapshot.py"
        Args       = $compArgs
      }
    }

    if ($Content) {
      $contentRan = $true
      $contArgs = @()
      $contArgs += '--ssot-root', $paths.ssot_root_abs
      $contArgs += '--out', $paths.out_abs

      $allTasks += [pscustomobject]@{
        Name       = "Content Agent"
        Exe        = $venvPython
        ScriptPath = "$RepoRoot/src/content_build.py"
        Args       = $contArgs
      }
    }

    # Execute Tasks Strategy:
    # 1. Run Daily Autopilot (Primary Dependency) - Sequential
    # 2. Run Secondary Agents (Compliance, Content) - Parallel if enabled

    $taskResults = @()

    $dailyTask = $allTasks | Where-Object { $_.Name -eq "Daily Autopilot" }
    # Split secondary tasks: Compliance must run last (sequentially) to capture all artifacts
    $complianceTask = $allTasks | Where-Object { $_.Name -eq "Compliance Agent" }
    $secondaryTasks = @($allTasks | Where-Object { $_.Name -ne "Daily Autopilot" -and $_.Name -ne "Compliance Agent" })

    # 1. Primary Task Execution
    if ($dailyTask) {
      $t = $dailyTask
      $res = [pscustomobject]@{ Name = $t.Name; Success = $false; Error = $null; ExitCode = 0; IsDaily = $t.IsDaily }
      try {
        if ($DryRun) {
          Write-Host "[DRYRUN] Would run $($t.Name)" -ForegroundColor Cyan
          $res.Success = $true
        }
        else {
          Write-Host "[$($t.Name)] Starting..."
          & $t.Exe $t.RawArgs
          $res.ExitCode = $LASTEXITCODE
          if ($LASTEXITCODE -ne 0) { throw "$($t.Name) failed: $LASTEXITCODE" }
          Write-Host "[$($t.Name)] Done."
          $res.Success = $true
        }
      }
      catch {
        Write-Host "[ERROR] $($t.Name): $_" -ForegroundColor Red
        $res.Error = $_
        $res.ExitCode = 1
        $taskResults += $res
        throw # Abort if Daily fails
      }
      $taskResults += $res
    }

    # 2. Secondary Tasks Execution
    if ($secondaryTasks.Count -gt 0) {
      $enableParallel = $Parallel
      if ($enableParallel -and $secondaryTasks.Count -le 1) { $enableParallel = $false }

      if ($enableParallel) {
        if ($PSVersionTable.PSVersion.Major -lt 7) {
          Write-Host "[WARN] Parallel execution requires PowerShell 7+. Falling back to sequential." -ForegroundColor Yellow
          $enableParallel = $false
        }
      }

      if ($enableParallel) {
        Write-Host "[AUTOPILOT] Running $($secondaryTasks.Count) secondary agents in PARALLEL..." -ForegroundColor Cyan
        $traceParent = $env:TRACEPARENT

        $secResults = $secondaryTasks | ForEach-Object -Parallel {
          $t = $_
          $res = [pscustomobject]@{ Name = $t.Name; Success = $false; Error = $null; ExitCode = 0; IsDaily = $t.IsDaily }
          try {
            $dry = $using:DryRun
            $tp = $using:traceParent
            if ($tp) { $env:TRACEPARENT = $tp }

            if ($dry) {
              Write-Host "[DRYRUN] Would run $($t.Name)" -ForegroundColor Cyan
              $res.Success = $true
              return $res
            }

            Write-Host "[$($t.Name)] Starting..."
            & $t.Exe $t.ScriptPath $t.Args

            $res.ExitCode = $LASTEXITCODE
            if ($LASTEXITCODE -ne 0) { throw "$($t.Name) failed: $LASTEXITCODE" }

            Write-Host "[$($t.Name)] Done."
            $res.Success = $true
          }
          catch {
            Write-Host "[PARALLEL ERROR] $($t.Name): $_" -ForegroundColor Red
            $res.Error = $_
            $res.ExitCode = 1
          }
          return $res
        } -ThrottleLimit 5
        $taskResults += $secResults
      }
      else {
        # Sequential Secondary
        Write-Host "[AUTOPILOT] Running $($secondaryTasks.Count) secondary agents sequentially..." -ForegroundColor Cyan
        foreach ($t in $secondaryTasks) {
          $res = [pscustomobject]@{ Name = $t.Name; Success = $false; Error = $null; ExitCode = 0; IsDaily = $t.IsDaily }
          try {
            if ($DryRun) {
              Write-Host "[DRYRUN] Would run $($t.Name)" -ForegroundColor Cyan
              $res.Success = $true
              $taskResults += $res
              continue
            }

            Write-Host "[$($t.Name)] Starting..."
            & $t.Exe $t.ScriptPath $t.Args

            $res.ExitCode = $LASTEXITCODE
            if ($LASTEXITCODE -ne 0) { throw "$($t.Name) failed: $LASTEXITCODE" }
            Write-Host "[$($t.Name)] Done."
            $res.Success = $true
          }
          catch {
            Write-Host "[ERROR] $($t.Name): $_" -ForegroundColor Red
            $res.Error = $_
            $res.ExitCode = 1
          }
          $taskResults += $res
        }
      }
    }

    # 3. Compliance Task Execution (Sequential, Last)
    if ($complianceTask) {
      $t = $complianceTask
      $res = [pscustomobject]@{ Name = $t.Name; Success = $false; Error = $null; ExitCode = 0; IsDaily = $t.IsDaily }
      try {
        if ($DryRun) {
          Write-Host "[DRYRUN] Would run $($t.Name)" -ForegroundColor Cyan
          $res.Success = $true
        }
        else {
          Write-Host "[$($t.Name)] Starting..."
          & $t.Exe $t.ScriptPath $t.Args
          $res.ExitCode = $LASTEXITCODE
          if ($LASTEXITCODE -ne 0) { throw "$($t.Name) failed: $LASTEXITCODE" }
          Write-Host "[$($t.Name)] Done."
          $res.Success = $true
        }
      }
      catch {
        Write-Host "[ERROR] $($t.Name): $_" -ForegroundColor Red
        $res.Error = $_
        $res.ExitCode = 1
      }
      $taskResults += $res
    }

    # Process Results
    foreach ($res in $taskResults) {
      if ($res.Name -eq "Daily Autopilot") {
        $dailyOk = $res.Success
        $dailyExit = $res.ExitCode
      }
      if ($res.Name -eq "Compliance Agent") { $complianceOk = $res.Success }
      if ($res.Name -eq "Content Agent") { $contentOk = $res.Success }
    }

    if (-not $dailyOk) {
      throw "Daily autopilot failed with exit code: $dailyExit"
    }

    $dailyDigestPath = [System.IO.Path]::GetFullPath((Join-Path $paths.out_abs "$dateStr\DAILY_DIGEST.md"))

    if ($Statepack) {
      $statepackRan = $true
      try {
        $statepackPath = Invoke-AutopilotStatepack -RepoRoot $RepoRoot -StatepackOutRel $paths.statepack_out_rel -StatepackOutAbs $paths.statepack_out_abs -StatepackPrefix $StatepackPrefix -DryRun:$DryRun
        $statepackExit = 0
        $statepackOk = $true
        Write-Host "[OK] Statepack: $statepackPath" -ForegroundColor Green
      }
      catch {
        $statepackExit = 1
        $statepackOk = $false
        throw
      }
    }

  }
  catch {
    $executionError = $_
    Write-Host "[ERROR] Autopilot Error: $_" -ForegroundColor Red
  }

  $finishedAt = Get-Date

  $status = 'ok'
  if ($Verify -and -not $verifyOk) { $status = 'error' }
  if (-not $dailyOk) { $status = 'error' }
  if ($Statepack -and -not $statepackOk) { $status = 'error' }
  if ($ComplianceSnapshot -and -not $complianceOk) { $status = 'error' }
  if ($Content -and -not $contentOk) { $status = 'error' }

  $summary = [pscustomobject]@{
    status           = $status
    timestamp        = $stamp
    date             = $dateStr
    verify_ran       = [bool]$verifyRan
    verify_ok        = [bool]$verifyOk
    daily_ok         = [bool]$dailyOk
    statepack_ran    = [bool]$statepackRan
    statepack_ok     = [bool]$statepackOk
    compliance_ran   = [bool]$complianceRan
    compliance_ok    = [bool]$complianceOk
    content_ran      = [bool]$contentRan
    content_ok       = [bool]$contentOk
    paths            = [pscustomobject]@{
      repo_root   = $RepoRoot
      vo3lkr_home = $(if ($autoHome) { $autoHome } else { '' })
      out         = $paths.out_abs
      ssot_root   = $paths.ssot_root_abs
      config      = $paths.config_abs
      digest      = $(if ($dailyDigestPath) { $dailyDigestPath } else { '' })
      statepack   = $(if ($statepackPath) { $statepackPath } else { '' })
    }
    exit_codes       = [pscustomobject]@{
      verify    = $verifyExit
      daily     = $dailyExit
      statepack = $statepackExit
    }
    config           = [pscustomobject]@{
      ensured  = $cfgEnsure.ensured
      action   = $cfgEnsure.action
      template = $(if ($cfgEnsure.template) { $cfgEnsure.template } else { '' })
    }
    duration_seconds = [Math]::Round(($finishedAt - $startedAt).TotalSeconds, 3)
  }

  if ($Json) {
    $summary | ConvertTo-Json -Depth 5 | Write-Output
  }
  else {
    Write-Host "`n[AUTOPILOT] Summary" -ForegroundColor Cyan
    Write-Host "  Verify: $(if($verifyRan){if($verifyOk){'OK'}else{'FAIL'}}else{'SKIP'})"
    Write-Host "  Daily: $(if($dailyOk){'OK'}else{'FAIL'})"
    Write-Host "  Statepack: $(if($statepackRan){if($statepackOk){'OK'}else{'FAIL'}}else{'SKIP'})"
    Write-Host "  Compliance: $(if($complianceRan){if($complianceOk){'OK'}else{'FAIL'}}else{'SKIP'})"
    Write-Host "  Content: $(if($contentRan){if($contentOk){'OK'}else{'FAIL'}}else{'SKIP'})"
  }

  if ($PassThru) {
    return $summary
  }

  if ($executionError) {
    throw $executionError
  }
}

Export-ModuleMember -Function *
