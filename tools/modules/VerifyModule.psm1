# VerifyModule.psm1
# Encapsulates the Invoke-Verify logic for the CI/CD pipeline.

# Ensure Vo3lkrCore is loaded
if (-not (Get-Module -Name Vo3lkrCore -ErrorAction SilentlyContinue)) {
  Import-Module (Join-Path $PSScriptRoot 'Vo3lkrCore.psm1') -ErrorAction Stop
}

# Ensure AuditModule is loaded
if (-not (Get-Module -Name AuditModule -ErrorAction SilentlyContinue)) {
  Import-Module (Join-Path $PSScriptRoot 'AuditModule.psm1') -ErrorAction Stop
}

# Ensure FolderSpecModule is loaded
if (-not (Get-Module -Name FolderSpecModule -ErrorAction SilentlyContinue)) {
  $fsModule = Join-Path $PSScriptRoot 'FolderSpecModule.psm1'
  if (Test-Path -LiteralPath $fsModule) {
    Import-Module $fsModule -ErrorAction Stop
  }
}

function Invoke-Verify {
  param(
    [Parameter(Mandatory = $true)][string]$RepoRoot,
    [Parameter(Mandatory = $false)][string]$Vo3lkrRoot,
    [Parameter(Mandatory = $false)][psobject]$FolderSpec,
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
    [switch]$Warmup,
    [Nullable[bool]]$StrictGate
  )

  if (-not $FolderSpec) {
    if (Get-Command Get-Vo3lkrFolderSpec -ErrorAction SilentlyContinue) {
      $FolderSpec = Get-Vo3lkrFolderSpec
    }
  }

  if ($Warmup) {
    Write-Host "[VERIFY] Running in WARMUP mode (populating caches)..." -ForegroundColor Cyan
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
    @{ Name = 'Evaluation metrics (eval/evaluation.py)'; Skip = $false }
  )

  # --- Distributed Tracing Setup ---
  # Generate W3C Trace Context for this run to propagate to child processes/jobs
  $traceId = -join ((1..32) | ForEach-Object { "0123456789abcdef"[(Get-Random -Maximum 16)] })
  $spanId = -join ((1..16) | ForEach-Object { "0123456789abcdef"[(Get-Random -Maximum 16)] })
  $traceParent = "00-${traceId}-${spanId}-01"
  $env:TRACEPARENT = $traceParent # Set for current process (sequential steps)
  Write-Host "[TRACE] Context initialized: $traceParent" -ForegroundColor DarkGray

  $startedAt = Get-Date
  $results = New-Object System.Collections.Generic.List[object]
  $failure = $null
  $qualityGateStrict = $false
  $qualityGateExit = $null
  $qualityGateStatus = $null

  $inputAbs = $(if ([System.IO.Path]::IsPathRooted($InputPath)) {
      [System.IO.Path]::GetFullPath($InputPath)
    }
    else {
      [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $InputPath))
    })

  $outDirAbs = $(if ([System.IO.Path]::IsPathRooted($Out)) {
      [System.IO.Path]::GetFullPath($Out)
    }
    else {
      [System.IO.Path]::GetFullPath((Join-Path $RepoRoot $Out))
    })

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

      $exitCode = 0
      if ($LASTEXITCODE) { $exitCode = [int]$LASTEXITCODE }
      if ($exitCode -ne 0) {
        throw "Non-zero exit code: $exitCode"
      }

      Write-Host ("[OK] {0} ({1:N2}s)" -f $Name, $sw.Elapsed.TotalSeconds) -ForegroundColor Green
      Add-StepResult -Name $Name -Status 'ok' -Seconds $sw.Elapsed.TotalSeconds -Command $CommandDisplay -ExitCode 0
    }
    catch {
      $sw.Stop()
      $exitCode = 1
      if ($LASTEXITCODE) { $exitCode = [int]$LASTEXITCODE }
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

  # --- Parallel Execution Start ---
  # Start Step 7 (Audit) and Step 8 (Statepack) in parallel jobs if not skipped
  $job7 = $null
  $job8 = $null
  $parallelStart = Get-Date

  if (-not $steps[6].Skip) {
    Write-Host "[PARALLEL] Starting Audit (Step 7) in background..." -ForegroundColor Cyan
    $job7 = Start-Job -Name "Step7_Audit" -ScriptBlock {
      param($root, $vRoot, $tp)
      $env:TRACEPARENT = $tp
      Set-Location $root
      # Use call operator & to ensure proper execution
      # Note: The child process will load its own FolderSpec via vo3lkr.ps1
      & pwsh -NoProfile -ExecutionPolicy Bypass -File "./vo3lkr.ps1" audit
      if ($LASTEXITCODE -ne 0) { throw "Audit failed with exit code $LASTEXITCODE" }
    } -ArgumentList $RepoRoot, $Vo3lkrRoot, $traceParent
  }

  if (-not $steps[7].Skip) {
    Write-Host "[PARALLEL] Starting Statepack (Step 8) in background..." -ForegroundColor Cyan
    $job8 = Start-Job -Name "Step8_Statepack" -ScriptBlock {
      param($root, $outRel, $prefix, $tp)
      $env:TRACEPARENT = $tp
      Set-Location $root
      $script = Join-Path $root 'tools\make_repo_root_zip.ps1'
      if (-not (Test-Path -LiteralPath $script)) { throw "Script not found: $script" }
      & pwsh -NoProfile -ExecutionPolicy Bypass -File $script -OutDir $outRel -Prefix $prefix
      if ($LASTEXITCODE -ne 0) { throw "Statepack failed with exit code $LASTEXITCODE" }
    } -ArgumentList $RepoRoot, $statepackOutRel, $StatepackPrefix, $traceParent
  }
  # --- Parallel Execution End ---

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
    $srcPath = Join-Path $RepoRoot 'src'
    $step3Cmd = "`"$venvPythonResolved`" -m compileall `"$srcPath`""
    Run-Step -Index 3 -Total $total -Name $steps[2].Name -Skip $steps[2].Skip -CommandDisplay $step3Cmd -Action {
      if (Test-Path -LiteralPath $srcPath) {
        & $venvPythonResolved -m compileall $srcPath
      }
    }

    # Step 4: tests
    $testsRunPath = Join-Path $RepoRoot 'tests\run.py'
    $step4Cmd = "`"$venvPythonResolved`" `"$testsRunPath`" --mode all"
    Run-Step -Index 4 -Total $total -Name $steps[3].Name -Skip $steps[3].Skip -CommandDisplay $step4Cmd -Action {
      if (-not (Test-Path -LiteralPath $testsRunPath)) {
        Write-Warning "tests/run.py not found. Skipping tests."
      }
      else {
        & $venvPythonResolved $testsRunPath --mode all
      }
    }

    # Step 5: quality gate
    $qgPath = Join-Path $RepoRoot 'tools\quality_gate.py'
    $step5Cmd = "`"$venvPythonResolved`" `"$qgPath`""
    Run-Step -Index 5 -Total $total -Name $steps[4].Name -Skip $steps[4].Skip -CommandDisplay $step5Cmd -Action {
      if (-not (Test-Path -LiteralPath $qgPath)) {
        Write-Warning "tools/quality_gate.py not found. Skipping quality gate."
      }
      else {
        $env:STRICT_GATE = if ($StrictGate -ne $null) { $StrictGate.ToString().ToLower() } else { "false" }
        & $venvPythonResolved $qgPath
        $qualityGateExit = $LASTEXITCODE
        # Capture status for summary
        if ($qualityGateExit -eq 0) { $qualityGateStatus = "pass" } else { $qualityGateStatus = "fail" }
        # Check strictness
        if ($env:STRICT_GATE -eq 'true') { $qualityGateStrict = $true }
      }
    }

    # Step 6: patches size guard
    $step6Cmd = "(check patches/ size <= 50MB)"
    Run-Step -Index 6 -Total $total -Name $steps[5].Name -Skip $steps[5].Skip -CommandDisplay $step6Cmd -Action {
      Assert-PatchesSizeGuard -RepoRoot $RepoRoot
    }

    # Step 7: audit
    $step7Cmd = 'pwsh ./vo3lkr.ps1 audit'
    Run-Step -Index 7 -Total $total -Name $steps[6].Name -Skip $steps[6].Skip -CommandDisplay $step7Cmd -Action {
      if ($job7) {
        $res = Receive-Job -Job $job7 -Wait
        $res | Write-Host
        if ($job7.State -ne 'Completed') {
          throw "Audit job failed with state $($job7.State)"
        }
        if ($job7.ChildJobs[0].JobStateInfo.State -eq 'Failed') {
          throw "Audit job execution failed"
        }
      }
      else {
        Invoke-Audit -RepoRoot $RepoRoot -FolderSpec $FolderSpec
      }
    }

    # Step 8: statepack
    $step8Cmd = "pwsh tools/make_repo_root_zip.ps1 -OutDir $statepackOutRel -Prefix $StatepackPrefix"
    Run-Step -Index 8 -Total $total -Name $steps[7].Name -Skip $steps[7].Skip -CommandDisplay $step8Cmd -Action {
      if ($job8) {
        $res = Receive-Job -Job $job8 -Wait
        $res | Write-Host
        if ($job8.State -ne 'Completed') {
          throw "Statepack job failed with state $($job8.State)"
        }
        if ($job8.ChildJobs[0].JobStateInfo.State -eq 'Failed') {
          throw "Statepack job execution failed"
        }
      }
      else {
        $script = Join-Path $RepoRoot 'tools\make_repo_root_zip.ps1'
        if (-not (Test-Path -LiteralPath $script)) { throw "Script not found: $script" }
        & pwsh -NoProfile -ExecutionPolicy Bypass -File $script -OutDir $statepackOutRel -Prefix $StatepackPrefix
      }
    }

    # Step 9: evaluation
    $evalPath = Join-Path $RepoRoot 'eval\evaluation.py'
    $step9Cmd = "`"$venvPythonResolved`" `"$evalPath`""
    Run-Step -Index 9 -Total $total -Name $steps[8].Name -Skip $steps[8].Skip -CommandDisplay $step9Cmd -Action {
      if (-not (Test-Path -LiteralPath $evalPath)) {
        Write-Warning "eval/evaluation.py not found. Skipping evaluation."
      }
      else {
        & $venvPythonResolved $evalPath
      }
    }

  }
  catch {
    $failure = $_.Exception.Message
    Write-Host "[VERIFY] Pipeline FAILED: $failure" -ForegroundColor Red
  }
  finally {
    # Cleanup jobs
    if ($job7) { Remove-Job -Job $job7 -Force -ErrorAction SilentlyContinue }
    if ($job8) { Remove-Job -Job $job8 -Force -ErrorAction SilentlyContinue }
  }

  $duration = [Math]::Round(((Get-Date) - $startedAt).TotalSeconds, 2)
  $status = if ($failure) { 'failed' } else { 'success' }

  # Generate summary
  $summary = [ordered]@{
    timestamp           = $startedAt.ToString('o')
    status              = $status
    duration_seconds    = $duration
    trace_id            = $traceId
    repo_root           = $RepoRoot
    input_path          = $InputPath
    output_path         = $Out
    statepack_out       = $StatepackOut
    strict_gate         = $qualityGateStrict
    quality_gate_status = $qualityGateStatus
    failure_reason      = $failure
    steps               = $results
  }

  $json = $summary | ConvertTo-Json -Depth 5
  Set-Content -LiteralPath $summaryPath -Value $json -Encoding utf8
  Write-Host "[VERIFY] Summary written to: $summaryPath" -ForegroundColor Gray

  if ($failure) {
    throw "Verify pipeline failed. See summary for details."
  }
}

Export-ModuleMember -Function Invoke-Verify
