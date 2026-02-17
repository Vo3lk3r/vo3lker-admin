param(
  [string]$DigestPath = "output/autopilot/morning_digest.md"
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
Set-Location $repo

pwsh ./tools/morning_digest.ps1 | Out-Null
& .\.venv\Scripts\python.exe tools/telegram_send_digest.py --digest $DigestPath | Out-Null

Write-Output "telegram_digest_sent=true"
