param(
  [switch]$Install
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path -LiteralPath "$PSScriptRoot\..").Path
$py = Join-Path $repo ".venv\Scripts\python.exe"
$pwsh = "C:\Program Files\PowerShell\7\pwsh.exe"

$depRunner = Join-Path $repo "tools\dependency_cve_runner.ps1"
$depCmd = ('cmd /c ""{0}" -NoProfile -ExecutionPolicy Bypass -File "{1}""' -f $pwsh, $depRunner)
$drillScript = Join-Path $repo "tools\backup_restore_drill_runner.ps1"
$drillCmd = ('cmd /c ""{0}" -NoProfile -ExecutionPolicy Bypass -File "{1}""' -f $pwsh, $drillScript)

if ($Install) {
  schtasks /Create /TN "VO3LK3R\Autopilot\Dependency_CVE_Daily" /TR $depCmd /SC DAILY /ST 04:20 /F | Out-Null
  schtasks /Create /TN "VO3LK3R\Autopilot\Backup_Restore_Drill_Weekly" /TR $drillCmd /SC WEEKLY /D SUN /ST 04:40 /F | Out-Null
}

schtasks /Query /TN "VO3LK3R\Autopilot\Dependency_CVE_Daily" /V /FO LIST
schtasks /Query /TN "VO3LK3R\Autopilot\Backup_Restore_Drill_Weekly" /V /FO LIST
