param(
    [string]$PythonExe = "python",
    [int]$RunLogMaxKB = 200
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$script = Join-Path $PSScriptRoot "skill_dashboard_aggregate.py"
$runLog = Join-Path $repoRoot "SKILL_AGGREGATION_RUN.md"
$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"

if (-not (Test-Path $script)) {
    throw "Missing aggregator script: $script"
}

Push-Location $repoRoot
try {
    # Rotate aggregation run log when it grows beyond threshold.
    if (Test-Path $runLog) {
        $sizeKB = [math]::Round((Get-Item $runLog).Length / 1KB, 2)
        if ($sizeKB -ge $RunLogMaxKB) {
            $archiveDir = Join-Path $repoRoot "logs"
            if (-not (Test-Path $archiveDir)) {
                New-Item -ItemType Directory -Path $archiveDir | Out-Null
            }
            $archive = Join-Path $archiveDir ("SKILL_AGGREGATION_RUN_{0}.md" -f (Get-Date -Format "yyyyMMdd_HHmmss"))
            Copy-Item $runLog $archive -Force
            Set-Content $runLog -Value "# SKILL_AGGREGATION_RUN`n" -Encoding UTF8
        }
    }

    & $PythonExe $script
    if ($LASTEXITCODE -ne 0) {
        throw "Aggregator exit code: $LASTEXITCODE"
    }
    Write-Host "[$stamp] skill dashboard aggregation ok"
    if (Test-Path $runLog) {
        Add-Content $runLog -Value "`n- Daily runner executed at $stamp" -Encoding UTF8
    }
} finally {
    Pop-Location
}
