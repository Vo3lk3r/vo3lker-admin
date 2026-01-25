# AuditModule.psm1
# Encapsulates the Invoke-Audit logic for the CI/CD pipeline.

# Ensure Vo3lkrCore is loaded
if (-not (Get-Module -Name Vo3lkrCore -ErrorAction SilentlyContinue)) {
    Import-Module (Join-Path $PSScriptRoot 'Vo3lkrCore.psm1') -ErrorAction Stop
}

function Invoke-Audit {
    param(
        $Vo3lkrRoot,
        $RepoRoot,
        $FolderSpec,
        [string]$Out = 'output'
    )

    Write-Host "[AUDIT] Starting governance audit..." -ForegroundColor Cyan

    $checks = @()
    $auditSuccess = $true

    # 1. Check SSOT Root (01_SYSTEM)
    $ssotPath = Join-Path $RepoRoot "01_SYSTEM"
    $ssotCheck = @{
        name    = "check_ssot"
        status  = "ok"
        details = "01_SYSTEM found"
    }

    if (-not (Test-Path $ssotPath)) {
        Write-Warning "[AUDIT] Critical: SSOT folder '01_SYSTEM' missing at $ssotPath"
        $ssotCheck.status = "fail"
        $ssotCheck.details = "01_SYSTEM missing"
        $auditSuccess = $false
    }
    else {
        Write-Host "[AUDIT] [OK] SSOT folder found: 01_SYSTEM" -ForegroundColor Green
    }
    $checks += $ssotCheck

    # 2. Check Python Environment & Run Setup Check
    $pythonCheck = @{
        name    = "check_python_setup"
        status  = "ok"
        details = ""
    }

    try {
        $pythonExe = Get-VenvPythonPath -RepoRoot $RepoRoot
        $pyVer = & $pythonExe --version 2>&1
        Write-Host "[AUDIT] [OK] Python available: $pyVer" -ForegroundColor Green

        Write-Host "[AUDIT] Running src/setup_check.py..." -ForegroundColor Cyan
        $setupCheckResult = & $pythonExe (Join-Path $RepoRoot "src/setup_check.py") 2>&1
        $exitCode = $LASTEXITCODE

        if ($exitCode -eq 0) {
            Write-Host "[AUDIT] [OK] Setup check passed." -ForegroundColor Green
            $pythonCheck.details = "Python $pyVer - Setup Check OK"
        }
        else {
            Write-Warning "[AUDIT] Setup check failed with exit code $exitCode."
            $pythonCheck.status = "fail"
            $pythonCheck.details = "Setup check failed (exit $exitCode)"
            $auditSuccess = $false
        }
    }
    catch {
        Write-Warning "[AUDIT] Python setup check failed: $_"
        $pythonCheck.status = "fail"
        $pythonCheck.details = "Error: $_"
        $auditSuccess = $false
    }
    $checks += $pythonCheck

    # Generate Summary
    $statusStr = "fail"
    if ($auditSuccess) { $statusStr = "pass" }

    $summary = @{
        timestamp = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss")
        checks    = $checks
        status    = $statusStr
    }

    # Write Summary
    $outAbs = ""
    if ([System.IO.Path]::IsPathRooted($Out)) {
        $outAbs = $Out
    }
    else {
        $outAbs = Join-Path $RepoRoot $Out
    }

    if (-not (Test-Path $outAbs)) { New-Item -ItemType Directory -Path $outAbs -Force | Out-Null }

    $summaryPath = Join-Path $outAbs "AUDIT_SUMMARY.json"
    $summary | ConvertTo-Json -Depth 4 | Set-Content -Path $summaryPath -Force

    if (-not $auditSuccess) {
        throw "Audit failed: Compliance checks did not pass."
    }

    Write-Host "[AUDIT] Governance audit completed successfully." -ForegroundColor Green
}

Export-ModuleMember -Function Invoke-Audit
    try {
        Assert-SsotRegistersStrict -SsotRoot (Join-Path $RepoRoot '01_SYSTEM') -Label 'repo' -FolderSpec $FolderSpec
        Write-Host "[AUDIT] [OK] Repo SSOT registers valid." -ForegroundColor Green
    }
    catch {
        Write-Warning "[AUDIT] Repo SSOT register validation failed: $_"
        $ssotRepoCheck.status = "fail"
        $ssotRepoCheck.details = $_.ToString()
        $auditSuccess = $false
    }
    $checks += $ssotRepoCheck

    # 4. Foundation Check (Folders & Docs)
    $foundationCheck = @{
        name    = "foundation_check"
        status  = "ok"
        details = "System folders and docs found"
    }
    try {
        # Root Folders
        foreach ($name in $FolderSpec.RootFolders) {
            $p = Join-Path $Vo3lkrRoot $name
            if (-not (Test-Path $p)) {
                throw "Missing root folder: $p"
            }
        }
        # System Subfolders
        foreach ($rel in $FolderSpec.SystemSubfolders) {
            $p = Join-Path $Vo3lkrRoot $rel
            if (-not (Test-Path $p)) {
                throw "Missing system subfolder: $p"
            }
        }
        # Base Docs
        $baseDir = Join-Path $Vo3lkrRoot '01_SYSTEM\base'
        foreach ($doc in $FolderSpec.BaseDocs) {
            $p = Join-Path $baseDir $doc
            if (-not (Test-Path $p)) {
                throw "Missing base doc: $p"
            }
        }
        Write-Host "[AUDIT] [OK] System foundation check passed." -ForegroundColor Green
    }
    catch {
        Write-Warning "[AUDIT] Foundation check failed: $_"
        $foundationCheck.status = "fail"
        $foundationCheck.details = $_.ToString()
        $auditSuccess = $false
    }
    $checks += $foundationCheck

    # Generate Summary
    $statusStr = "fail"
    if ($auditSuccess) { $statusStr = "pass" }

    $summary = @{
        timestamp = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss")
        checks    = $checks
        status    = $statusStr
    }

    # Write Summary
    $outAbs = ""
    if ([System.IO.Path]::IsPathRooted($Out)) {
        $outAbs = $Out
    }
    else {
        $outAbs = Join-Path $RepoRoot $Out
    }

    if (-not (Test-Path $outAbs)) { New-Item -ItemType Directory -Path $outAbs -Force | Out-Null }

    $summaryPath = Join-Path $outAbs "AUDIT_SUMMARY.json"
    $summary | ConvertTo-Json -Depth 4 | Set-Content -Path $summaryPath -Force

    if (-not $auditSuccess) {
        throw "Audit failed: Compliance checks did not pass."
    }

    Write-Host "[AUDIT] Governance audit completed successfully." -ForegroundColor Green
}

Export-ModuleMember -Function Invoke-Audit
