Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$taskName = 'Vo3lk3r-Doctor'
$baseDir = Join-Path $env:USERPROFILE 'Vo3lk3r_Doctor'
$script = Join-Path $baseDir 'vo3lkr_doctor.ps1'

# Ensure base directory exists
New-Item -ItemType Directory -Force -Path $baseDir | Out-Null

# Create wrapper script if missing
if (!(Test-Path -LiteralPath $script)) {
  $repo = 'C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check'
  $doctor = Join-Path $repo 'tools\doctor.ps1'
  $maxDepth = 6
  $openReport = $false

  $wrapper = @'
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repo    = 'C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check'
$doctor  = Join-Path $repo 'tools\doctor.ps1'
$maxDepth = 6
$openReport = $false

if (!(Test-Path -LiteralPath $doctor)) { Write-Error "Doctor script not found: $doctor"; exit 1 }

Write-Host "Running Vo3lk3r Doctor: $doctor"
& pwsh -NoProfile -ExecutionPolicy Bypass -File $doctor -MaxDepth $maxDepth -OpenReport:$openReport
$exit = $LASTEXITCODE
Write-Host "Vo3lk3r Doctor completed with exit code: $exit"
exit $exit
'@

  $wrapper | Set-Content -LiteralPath $script -Encoding UTF8
}

# Choose PowerShell executable
$psExe = 'pwsh'
if (-not (Get-Command 'pwsh' -ErrorAction SilentlyContinue)) { $psExe = 'powershell.exe' }

# Task action (report only; no autopush by default)
$cmd = "$psExe -NoProfile -ExecutionPolicy Bypass -File `"$script`" -MaxDepth 6"

# Create / replace task (limited rights, current user). Fallback to Startup shortcut if creation fails.
$created = $false
try {
  schtasks.exe /Create /TN $taskName /SC ONLOGON /RL LIMITED /RU $env:USERNAME /F /TR $cmd | Out-Null
  schtasks.exe /Query /TN $taskName | Out-Null
  $created = $true
}
catch {
  $created = $false
}

if ($created) {
  Write-Host "Installed scheduled task: $taskName"
}
else {
  Write-Warning "Scheduled task creation failed or requires elevation. Installing Startup shortcut instead."
  $startup = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'
  $link = Join-Path $startup 'Vo3lk3r-Doctor.lnk'
  $ws = New-Object -ComObject WScript.Shell
  $sc = $ws.CreateShortcut($link)
  $sc.TargetPath = $psExe
  $sc.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$script`" -MaxDepth 6"
  $sc.WorkingDirectory = $baseDir
  $sc.Save()
  Write-Host "Installed Startup shortcut: $link"
}
