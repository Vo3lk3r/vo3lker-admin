param(
  [switch]$Install = $true
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
$py = Join-Path $repo ".venv\Scripts\python.exe"
$digestScript = Join-Path $repo "tools\telegram_daily_digest.ps1"
$botCmd = "`"$py`" tools/telegram_command_bot.py --once"

if (-not $Install) {
  schtasks /Delete /TN "VO3LK3R\Autopilot\Telegram_Command_Bot" /F 2>$null | Out-Null
  schtasks /Delete /TN "VO3LK3R\Autopilot\Telegram_Daily_Digest" /F 2>$null | Out-Null
  Write-Output "telegram_ops_tasks_removed=true"
  exit 0
}

$trBot = "cmd /c `"cd /d `"$repo`" && $botCmd`""
$trDigest = ('cmd /c ""C:\Program Files\PowerShell\7\pwsh.exe" -NoProfile -ExecutionPolicy Bypass -File "{0}""' -f $digestScript)

schtasks /Create /TN "VO3LK3R\Autopilot\Telegram_Command_Bot" /TR $trBot /SC MINUTE /MO 5 /ST 00:01 /F | Out-Null
schtasks /Create /TN "VO3LK3R\Autopilot\Telegram_Daily_Digest" /TR $trDigest /SC DAILY /ST 06:10 /F | Out-Null

Write-Output "telegram_ops_tasks_installed=true"
schtasks /Query /TN "VO3LK3R\Autopilot\Telegram_Command_Bot" /V /FO LIST
schtasks /Query /TN "VO3LK3R\Autopilot\Telegram_Daily_Digest" /V /FO LIST
