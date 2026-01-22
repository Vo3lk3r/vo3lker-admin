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

    # 2. Check Python Environment
    $pythonCheck = @{
        name    = "check_python"
        status  = "ok"
        details = ""
    }

    try {
        $pythonExe = Get-VenvPythonPath -RepoRoot $RepoRoot
        $pyVer = & $pythonExe --version 2>&1
        Write-Host "[AUDIT] [OK] Python available: $pyVer" -ForegroundColor Green
        $pythonCheck.details = $pyVer
    }
    catch {
        Write-Warning "[AUDIT] Python not found or invalid: $_"
        $pythonCheck.status = "warn"
        $pythonCheck.details = "Python executable not found or failed: $_"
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
