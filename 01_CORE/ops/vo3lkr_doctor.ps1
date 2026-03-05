[CmdletBinding()]
param(
  [string]$Root = "C:\Users\volke\Vo3lk3r",
  [switch]$JsonOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function SafeStr([string]$s){
  if([string]::IsNullOrWhiteSpace($s)){ return "" }
  # never leak secrets-like strings (very conservative)
  if($s -match "(token|secret|apikey|api_key|password|bearer)"){ return "[REDACTED]" }
  return $s
}

function CmdInfo([string]$name){
  $cmd = Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
  if(-not $cmd){
    return [pscustomobject]@{ name=$name; found=$false; source=""; version=""; note="not found" }
  }
  $src = ""
  try { $src = $cmd.Source } catch { $src = "" }
  $ver = ""
  try {
    switch($name){
      "pwsh"   { $ver = (pwsh -NoProfile -Command '$PSVersionTable.PSVersion.ToString()' 2>$null) }
      "git"    { $ver = (git --version 2>$null) }
      "gh"     { $ver = (gh --version 2>$null | Select-Object -First 1) }
      "jq"     { $ver = (jq --version 2>$null) }
      "7z"     { $ver = (7z 2>$null | Select-Object -First 1) }
      "python" { $ver = (python --version 2>$null) }
      "node"   { $ver = (node --version 2>$null) }
      "npm"    { $ver = (npm --version 2>$null) }
      "winget" { $ver = (winget --version 2>$null) }
      default   { $ver = "" }
    }
  } catch { $ver = "" }

  $safeSource = SafeStr($src)
  $safeVersion = SafeStr([string]$ver)
  if($null -eq $safeVersion){ $safeVersion = "" }

  return [pscustomobject]@{
    name    = $name
    found   = $true
    source  = $safeSource
    version = $safeVersion.Trim()
    note    = ""
  }
}

function CheckWingetAccess(){
  # detects the earlier "Access denied" starting winget.exe from WindowsApps
  $r = [pscustomobject]@{ ok=$false; reason="unknown"; path=""; hint="" }
  try {
    $p = (where.exe winget 2>$null | Select-Object -First 1)
    if($p){ $r.path = SafeStr($p) }
    $null = (winget --version 2>$null)
    if($LASTEXITCODE -eq 0){
      $r.ok = $true
      $r.reason = "ok"
      return $r
    }
    $r.ok = $false
    $r.reason = "winget returned nonzero"
    $r.hint = "If you see ACCESS DENIED for WindowsApps\\winget.exe, run in a normal user session (not SYSTEM) or reinstall DesktopAppInstaller."
    return $r
  } catch {
    $msg = SafeStr($_.Exception.Message)
    $r.ok = $false
    $r.reason = $msg
    if($msg -match "Zugriff verweigert|Access is denied"){
      $r.hint = "Access denied to winget.exe. Try: Windows Store -> 'App Installer' update, or run from an interactive user session; avoid SYSTEM context."
    } else {
      $r.hint = "winget not usable. Doctor will still work offline; installs should be deferred."
    }
    return $r
  }
}

function CheckCodex(){
  # best-effort: just detect presence
  $c = Get-Command codex -ErrorAction SilentlyContinue | Select-Object -First 1
  if(-not $c){
    return [pscustomobject]@{ found=$false; source=""; note="codex not in PATH (ok if you use integrated Codex runner)" }
  }
  return [pscustomobject]@{ found=$true; source=SafeStr($c.Source); note="" }
}

$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$OutDir = Join-Path $Root "output\doctor"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$reportTxt = Join-Path $OutDir ("doctor_report_" + $ts + ".txt")
$reportJson= Join-Path $OutDir ("doctor_report_" + $ts + ".json")

$tools = @("pwsh","git","gh","jq","7z","python","node","npm","winget")
$toolInfos = foreach($t in $tools){ CmdInfo $t }

$wingetAccess = CheckWingetAccess
$codex = CheckCodex

# PATH sanity: show only first 10 entries, redact suspicious
$pathUser    = [Environment]::GetEnvironmentVariable("Path","User")
$pathMachine = [Environment]::GetEnvironmentVariable("Path","Machine")
$pathPreview = @()
foreach($p in (($pathUser + ";" + $pathMachine) -split ";" | Where-Object { $_ -and $_.Trim() } | Select-Object -First 10)){
  $pathPreview += (SafeStr($p.Trim()))
}

# jq locate (fast, no full C:\ scan)
$jqWhere = @()
try { $jqWhere = @(where.exe jq 2>$null) } catch { $jqWhere = @() }

# Build fix suggestions
$fix = New-Object System.Collections.Generic.List[object]
if(-not ($toolInfos | Where-Object name -eq "jq").found){
  $fix.Add([pscustomobject]@{
    id="FIX_JQ_INSTALL"
    risk="MEDIUM"
    description="Install jq via winget"
    command="winget install jqlang.jq -e"
    note="After install: open a new terminal then run: jq --version"
  })
}

if(($toolInfos | Where-Object name -eq "7z").found -eq $false){
  $fix.Add([pscustomobject]@{
    id="FIX_7ZIP_INSTALL"
    risk="MEDIUM"
    description="Install 7zip via winget"
    command="winget install 7zip.7zip -e"
    note="After install: open new terminal then run: 7z"
  })
}

if(($toolInfos | Where-Object name -eq "gh").found -eq $false){
  $fix.Add([pscustomobject]@{
    id="FIX_GH_INSTALL"
    risk="MEDIUM"
    description="Install GitHub CLI via winget"
    command="winget install GitHub.cli -e"
    note="After install: gh --version"
  })
}

if($wingetAccess.ok -eq $false){
  $fix.Add([pscustomobject]@{
    id="FIX_WINGET_ACCESS"
    risk="MEDIUM"
    description="winget access problem detected"
    command="(Get-AppxPackage Microsoft.DesktopAppInstaller).Version"
    note=$wingetAccess.hint
  })
}

$result = [pscustomobject]@{
  timestamp    = $ts
  root         = SafeStr($Root)
  tools        = $toolInfos
  winget       = $wingetAccess
  codex        = $codex
  path_preview = $pathPreview
  jq_where     = @($jqWhere | ForEach-Object { SafeStr($_) })
  fixes        = $fix
}

$result | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 -LiteralPath $reportJson

if(-not $JsonOnly){
  $lines = New-Object System.Collections.Generic.List[string]
  $lines.Add("VO3LK3R DOCTOR  |  " + $ts)
  $lines.Add("Root: " + $Root)
  $lines.Add("")
  $lines.Add("Tools:")
  foreach($t in $toolInfos){
    $lines.Add((" - {0,-7} found={1}  {2}  {3}" -f $t.name, $t.found, $t.version, $t.source))
  }
  $lines.Add("")
  $lines.Add("Winget: ok=" + $wingetAccess.ok + "  reason=" + $wingetAccess.reason)
  if($wingetAccess.hint){ $lines.Add("  hint: " + $wingetAccess.hint) }
  $lines.Add("")
  $lines.Add("jq where.exe:")
  if($result.jq_where.Count -gt 0){ foreach($p in $result.jq_where){ $lines.Add(" - " + $p) } } else { $lines.Add(" - (none)") }
  $lines.Add("")
  $lines.Add("Fix suggestions:")
  if($result.fixes.Count -gt 0){
    foreach($f in $result.fixes){
      $lines.Add((" - {0} [{1}] {2}" -f $f.id, $f.risk, $f.description))
      $lines.Add(("   cmd: {0}" -f $f.command))
      if($f.note){ $lines.Add(("   note: {0}" -f $f.note)) }
    }
  } else {
    $lines.Add(" - none")
  }

  $lines | Set-Content -Encoding UTF8 -LiteralPath $reportTxt
  Write-Host ("OK doctor_json=" + $reportJson) -ForegroundColor Green
  Write-Host ("OK doctor_txt="  + $reportTxt)  -ForegroundColor Green
}

