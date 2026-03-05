param(
  [string]$EnvPath = "C:\Users\volke\Vo3lk3r\01_SYSTEM\SECRETS\clean\.env",
  [string]$OutDir  = "C:\Users\volke\Vo3lk3r\tools\healthcheck\out"
)

$ErrorActionPreference = "Stop"

function Load-DotEnv([string]$p){
  if(!(Test-Path $p)){ throw "Missing .env: $p" }
  Get-Content $p | ForEach-Object {
    if($_ -match '^\s*#' -or $_ -notmatch '='){ return }
    $k,$v = $_.Split('=',2)
    [Environment]::SetEnvironmentVariable($k.Trim(), $v.Trim(), "Process")
  }
}

function HttpStatus([scriptblock]$call){
  try { & $call | Out-Null; return 200 }
  catch {
    try { return [int]$_.Exception.Response.StatusCode } catch { return -1 }
  }
}

function Tg-Send([string]$text){
  $token = $env:TELEGRAM_BOT_TOKEN
  $chat  = $env:TELEGRAM_CHAT_ID
  if([string]::IsNullOrWhiteSpace($token) -or [string]::IsNullOrWhiteSpace($chat)){ return $false }

  $body = @{ chat_id=$chat; text=$text } | ConvertTo-Json
  $r = Invoke-RestMethod -Method POST -Uri ("https://api.telegram.org/bot{0}/sendMessage" -f $token) `
        -ContentType "application/json" -Body $body -TimeoutSec 20 -ErrorAction Stop
  return [bool]$r.ok
}

Load-DotEnv $EnvPath
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$gh = $env:GITHUB_TOKEN
$oa = $env:OPENAI_API_KEY
$tg = $env:TELEGRAM_BOT_TOKEN

$ghS = HttpStatus { Invoke-RestMethod -Method GET -Uri "https://api.github.com/user" -Headers @{ Authorization="Bearer $gh"; "User-Agent"="vo3lkr"; Accept="application/vnd.github+json" } -TimeoutSec 20 -ErrorAction Stop }
$oaS = HttpStatus { Invoke-RestMethod -Method GET -Uri "https://api.openai.com/v1/models" -Headers @{ Authorization="Bearer $oa" } -TimeoutSec 20 -ErrorAction Stop }
$tgS = HttpStatus { Invoke-RestMethod -Method GET -Uri ("https://api.telegram.org/bot{0}/getMe" -f $tg) -TimeoutSec 20 -ErrorAction Stop }

$ok = ($ghS -eq 200 -and $oaS -eq 200 -and $tgS -eq 200)

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$out = Join-Path $OutDir ("key_health_{0}.json" -f $stamp)

$payload = [ordered]@{
  ts = (Get-Date).ToString("s")
  ok = $ok
  status = @{
    github   = $ghS
    openai   = $oaS
    telegram = $tgS
  }
}
$payload | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $out -Encoding UTF8

# Telegram notify (no secrets)
if($ok){
  Tg-Send ("✅ Vo3lk3r Key-Health OK | GH=$ghS OA=$oaS TG=$tgS | $($payload.ts)") | Out-Null
} else {
  Tg-Send ("❌ Vo3lk3r Key-Health FAIL | GH=$ghS OA=$oaS TG=$tgS | $($payload.ts)") | Out-Null
}

Write-Host "OK=$ok  GH=$ghS OA=$oaS TG=$tgS"
Write-Host "Report: $out"
