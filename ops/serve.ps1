[CmdletBinding()]
Param(
  [int]$Port = 8787,
  [int]$RefreshSec = 2,
  [string]$RepoRoot = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = if ($RepoRoot) { (Resolve-Path -LiteralPath $RepoRoot).Path } else { (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path }
$outOps   = Join-Path $repoRoot "out\ops"
$collect  = Join-Path $repoRoot "ops\collect_status.ps1"
$dash     = Join-Path $repoRoot "ops\dashboard.html"

# 1) Ensure out\ops exists
New-Item -ItemType Directory -Force -Path $outOps | Out-Null

# 2) Collect once (only if script exists)
if (Test-Path -LiteralPath $collect) {
  pwsh -NoProfile -ExecutionPolicy Bypass -File $collect -OutDir $outOps -RepoRoot $repoRoot | Out-Host
} else {
  Write-Host "[WARN] collect_status.ps1 missing: $collect" -ForegroundColor Yellow
}

# 3) Copy dashboard.html to out\ops\index.html if present (fallback otherwise)
if (Test-Path -LiteralPath $dash) {
  Copy-Item -Force $dash (Join-Path $outOps "index.html")
} else {
  @"
<!doctype html>
<html><head><meta charset="utf-8"><title>Vo3lk3r Ops</title></head>
<body><h1>Vo3lk3r Ops Monitor</h1><p>dashboard.html not found; using fallback.</p></body></html>
"@ | Set-Content -Encoding UTF8 (Join-Path $outOps "index.html")
}

# 4) Background refresh job (only if collect exists)
$job = $null
if (Test-Path -LiteralPath $collect) {
  $job = Start-Job -ScriptBlock {
    param($collect, $outOps, $repoRoot, $RefreshSec)
    while ($true) {
      try {
        pwsh -NoProfile -ExecutionPolicy Bypass -File $collect -OutDir $outOps -RepoRoot $repoRoot | Out-Null
      } catch {}
      Start-Sleep -Seconds $RefreshSec
    }
  } -ArgumentList $collect, $outOps, $repoRoot, $RefreshSec
}

try {
  Set-Location $outOps
  Write-Host ""
  Write-Host "Vo3lk3r Ops Monitor running:" -ForegroundColor Cyan
  Write-Host ("  http://localhost:{0}/" -f $Port) -ForegroundColor Cyan
  Write-Host "Press Ctrl+C to stop." -ForegroundColor DarkGray
  Write-Host ""

  $py = Get-Command python -ErrorAction SilentlyContinue
  if ($py) {
    python -m http.server $Port | Out-Host
  } else {
    $prefix = "http://localhost:$Port/"
    $listener = New-Object System.Net.HttpListener
    $listener.Prefixes.Add($prefix)
    $listener.Start()
    while ($listener.IsListening) {
      $ctx = $listener.GetContext()
      $path = $ctx.Request.Url.AbsolutePath.TrimStart("/")
      if ([string]::IsNullOrWhiteSpace($path)) { $path = "index.html" }
      $file = Join-Path (Get-Location).Path $path
      if (-not (Test-Path -LiteralPath $file)) { $file = Join-Path (Get-Location).Path "index.html" }

      $bytes = [System.IO.File]::ReadAllBytes($file)
      $ctx.Response.StatusCode = 200
      $ctx.Response.ContentType = "text/html; charset=utf-8"
      $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
      $ctx.Response.OutputStream.Close()
    }
  }
}
finally {
  if ($job) {
    try { Stop-Job $job -Force -ErrorAction SilentlyContinue | Out-Null } catch {}
    try { Remove-Job $job -Force -ErrorAction SilentlyContinue | Out-Null } catch {}
  }
}
