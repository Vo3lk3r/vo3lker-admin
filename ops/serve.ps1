param(
  [int]$Port = 8787
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# Always run from repo root (where this script lives under ops/)
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot ".." )).Path

# 1) Collect status once (creates out/ops/status.json)
pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repoRoot "ops\collect_status.ps1") -OutDir ".\out\ops" -RepoRoot $repoRoot | Out-Host

# 2) Copy dashboard.html next to status.json so Python can serve one folder
$outOps = Join-Path $repoRoot "out\ops"
Copy-Item -Force (Join-Path $repoRoot "ops\dashboard.html") (Join-Path $outOps "index.html")

# 3) Start a small loop that refreshes status.json
$job = Start-Job -ScriptBlock {
  param($repoRoot)
  while ($true) {
    try {
      pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repoRoot "ops\collect_status.ps1") -OutDir ".\out\ops" -RepoRoot $repoRoot | Out-Null
    }
    catch {}
    Start-Sleep -Seconds 2
  }
} -ArgumentList $repoRoot

# 4) Serve out/ops via python (built-in)
Set-Location $outOps
Write-Host ""
Write-Host "Vo3lk3r Ops Monitor running:"
Write-Host "  http://localhost:$Port/"
Write-Host "Press Ctrl+C to stop."
Write-Host ""

try {
  python -m http.server $Port | Out-Host
}
finally {
  Stop-Job $job -Force -ErrorAction SilentlyContinue | Out-Null
  Remove-Job $job -Force -ErrorAction SilentlyContinue | Out-Null
}
