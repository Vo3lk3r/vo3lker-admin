param()

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$engine = Join-Path $root "01_CORE\backup\restore_engine.py"
$backupDir = Join-Path $root "04_OUTPUT\backups"
$logFile = Join-Path $root "01_CORE\monitoring\logs\restore.log"

if (-not (Test-Path $engine -PathType Leaf)) {
  throw "restore_engine.py not found: $engine"
}
if (-not (Test-Path $backupDir -PathType Container)) {
  throw "Backup directory not found: $backupDir"
}

$backups = Get-ChildItem -Path $backupDir -Filter "backup_*.zip" -File | Sort-Object LastWriteTime -Descending
if ($backups.Count -eq 0) {
  Write-Output "No backups found."
  exit 1
}

Write-Output "Available backups:"
for ($i = 0; $i -lt $backups.Count; $i++) {
  $num = $i + 1
  $b = $backups[$i]
  Write-Output ("[{0}] {1} ({2} bytes, {3})" -f $num, $b.Name, $b.Length, $b.LastWriteTime)
}

$choice = Read-Host "Select backup number to restore"
if (-not ($choice -match '^[0-9]+$')) {
  throw "Invalid selection."
}
$idx = [int]$choice - 1
if ($idx -lt 0 -or $idx -ge $backups.Count) {
  throw "Selection out of range."
}

$selected = $backups[$idx]
$confirm = Read-Host ("Confirm restore from '{0}'? Type YES to continue" -f $selected.Name)
if ($confirm -ne "YES") {
  Write-Output "Restore cancelled."
  exit 0
}

$env:PYTHONPATH = "$root\01_CORE;$env:PYTHONPATH"
python $engine --backup $selected.Name --confirm
$rc = $LASTEXITCODE

$entry = @{
  time = (Get-Date).ToUniversalTime().ToString("o")
  event = "restore_script_run"
  payload = @{
    selected_backup = $selected.Name
    exit_code = $rc
  }
} | ConvertTo-Json -Compress
Add-Content -Path $logFile -Value $entry -Encoding utf8

exit $rc
