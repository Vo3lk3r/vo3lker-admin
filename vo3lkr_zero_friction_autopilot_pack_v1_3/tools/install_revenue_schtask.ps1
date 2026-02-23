param(
    [string]$TaskName = "Vo3lk3r Revenue SAFE MODE",
    [string]$StartTime = "07:00"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repoRoot = Split-Path -Parent $PSScriptRoot
$runner = Join-Path $repoRoot "tools\revenue_safe_run_once.ps1"
if (-not (Test-Path $runner)) {
    throw "Runner fehlt: $runner"
}

$pwsh = (Get-Command pwsh -ErrorAction SilentlyContinue).Source
if (-not $pwsh) {
    throw "pwsh nicht gefunden."
}

$cmd = "`"$pwsh`" -NoProfile -ExecutionPolicy Bypass -File `"$runner`" -NoMirror"
$start = $StartTime

$create = @(
    "/Create",
    "/TN", $TaskName,
    "/SC", "DAILY",
    "/MO", "1",
    "/ST", $start,
    "/TR", $cmd,
    "/RL", "LIMITED",
    "/F"
)

& schtasks.exe @create | Out-Host
if ($LASTEXITCODE -ne 0) {
    throw "Task konnte nicht erstellt werden. ExitCode: $LASTEXITCODE"
}

Write-Host "Task erstellt: $TaskName"
Write-Host "Nächste Schritte:"
Write-Host "1) Task prüfen: schtasks /Query /TN `"$TaskName`" /V /FO LIST"
Write-Host "2) Optional starten: schtasks /Run /TN `"$TaskName`""
