param(
    [string]$TaskName = "Vo3lk3r Revenue All-in-One SAFE MODE"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

& schtasks.exe /Delete /TN $TaskName /F | Out-Host
if ($LASTEXITCODE -ne 0) {
    throw "Task konnte nicht entfernt werden. ExitCode: $LASTEXITCODE"
}

Write-Host "Task entfernt: $TaskName"
Write-Host "Nächste Schritte:"
Write-Host "1) Prüfen: schtasks /Query /TN `"$TaskName`""
