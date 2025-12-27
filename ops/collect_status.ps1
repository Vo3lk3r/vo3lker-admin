param(
  [string]$OutDir = ".\out\ops",
  [string]$RepoRoot = "."
)


Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"


try {
  Write-Host "[DEBUG] Entered try block" -ForegroundColor Cyan

  function Ensure-Dir([string]$p) {
    if (-not (Test-Path $p)) { New-Item -ItemType Directory -Force -Path $p | Out-Null }
  }

  function Safe-GetContentJson([string]$path) {
    try {
      if (Test-Path $path) { return (Get-Content $path -Raw | ConvertFrom-Json) }
    }
    catch { }
    return $null
  }

  function LatestFiles([string]$repo, [string]$base, [string]$pattern, [int]$n = 10) {
    $p = Join-Path $repo $base
    if (-not (Test-Path $p)) { return @() }
    Get-ChildItem $p -Recurse -File -Filter $pattern -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First $n |
    ForEach-Object {
      [pscustomobject]@{
        name     = $_.Name
        path     = $_.FullName.Substring($repo.Length).TrimStart("\")
        sizeMB   = [math]::Round($_.Length / 1MB, 2)
        modified = $_.LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
      }
    }
  }


  # --- Resolve repo root (absolute) ---
  Write-Host "[DEBUG] Resolving repo root: $RepoRoot" -ForegroundColor Cyan
  $repo = (Resolve-Path $RepoRoot).Path
  Write-Host "[DEBUG] Repo root resolved: $repo" -ForegroundColor Cyan


  # --- Ensure output directory exists (absolute) ---
  $outAbs = Join-Path $repo $OutDir
  Write-Host "[DEBUG] Output dir: $outAbs" -ForegroundColor Cyan
  Ensure-Dir $outAbs
  Write-Host "[DEBUG] Output dir ensured" -ForegroundColor Cyan


  # --- System metrics ---
  Write-Host "[DEBUG] Collecting system metrics" -ForegroundColor Cyan
  $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
  $os = Get-CimInstance Win32_OperatingSystem
  Write-Host "[DEBUG] System metrics collected" -ForegroundColor Cyan

  $ramTotalGB = [math]::Round(($os.TotalVisibleMemorySize / 1MB), 2)
  $ramFreeGB = [math]::Round(($os.FreePhysicalMemory / 1MB), 2)
  $ramUsedGB = [math]::Round(($ramTotalGB - $ramFreeGB), 2)

  $drives = Get-PSDrive -PSProvider FileSystem | ForEach-Object {
    [pscustomobject]@{
      name   = $_.Name
      usedGB = if ($_.Used) { [math]::Round(($_.Used / 1GB), 2) } else { $null }
      freeGB = if ($_.Free) { [math]::Round(($_.Free / 1GB), 2) } else { $null }
      root   = $_.Root
    }
  }

  # --- Git status (optional) ---
  $git = $null
  try {
    if (Get-Command git -ErrorAction SilentlyContinue) {
      $branch = (git -C $repo rev-parse --abbrev-ref HEAD 2>$null).Trim()
      $dirty = ((git -C $repo status --porcelain 2>$null) | Measure-Object).Count -gt 0
      $lastCommit = (git -C $repo log -1 --pretty=format:"%h %ad %s" --date=iso-strict 2>$null)
      $git = [pscustomobject]@{ branch = $branch; dirty = $dirty; lastCommit = $lastCommit }
    }
  }
  catch { }

  # --- Docker status (optional) ---
  $docker = $null
  try {
    if (Get-Command docker -ErrorAction SilentlyContinue) {
      $ps = (docker ps --format "{{.Names}}|{{.Status}}|{{.Image}}" 2>$null) | ForEach-Object {
        $parts = $_.Split("|")
        [pscustomobject]@{ name = $parts[0]; status = $parts[1]; image = $parts[2] }
      }
      $docker = [pscustomobject]@{ running = ($ps | Measure-Object).Count; containers = $ps }
    }
  }
  catch { }

  # --- Vo3lk3r summary + artifacts (best-effort) ---
  $lastSummary = $null
  $lastSummaryPath = Join-Path $repo "LAST_SUMMARY.json"
  if (-not (Test-Path $lastSummaryPath)) {
    $cand = @(
      (Join-Path $repo "reports\LAST_SUMMARY.json"),
      (Join-Path $repo "out\LAST_SUMMARY.json"),
      (Join-Path $repo "output\LAST_SUMMARY.json")
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($cand) { $lastSummaryPath = $cand }
  }
  $lastSummary = Safe-GetContentJson $lastSummaryPath

  $latestZips = @()
  $latestZips += LatestFiles $repo "reports" "*.zip" 8
  $latestZips += LatestFiles $repo "out" "*.zip" 8
  $latestZips += LatestFiles $repo "output" "*.zip" 8
  $latestZips = $latestZips | Sort-Object modified -Descending | Select-Object -First 12

  $latestReports = @()
  $latestReports += LatestFiles $repo "reports" "*.md" 8
  $latestReports += LatestFiles $repo "reports" "*.json" 8
  $latestReports = $latestReports | Sort-Object modified -Descending | Select-Object -First 12

  # --- Compose status ---
  $status = [pscustomobject]@{
    generatedAt = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    repoRoot    = $repo
    system      = [pscustomobject]@{
      cpuName    = $cpu.Name
      cpuCores   = $cpu.NumberOfCores
      cpuLogical = $cpu.NumberOfLogicalProcessors
      ramTotalGB = $ramTotalGB
      ramUsedGB  = $ramUsedGB
      ramFreeGB  = $ramFreeGB
      drives     = $drives
    }
    git         = $git
    docker      = $docker
    vo3lkr      = [pscustomobject]@{
      lastSummaryPath = if (Test-Path $lastSummaryPath) { $lastSummaryPath.Substring($repo.Length).TrimStart("\") } else { $null }
      lastSummary     = $lastSummary
      latestZips      = $latestZips
      latestReports   = $latestReports
      quickCommands   = @(
        @{ name = "Audit"; cmd = "pwsh -NoProfile -ExecutionPolicy Bypass -File .\vo3lk3r.ps1 audit" },
        @{ name = "Weekly Pack"; cmd = "pwsh -NoProfile -ExecutionPolicy Bypass -File .\weekly_pack.ps1" },
        @{ name = "Dashboard"; cmd = "pwsh -NoProfile -ExecutionPolicy Bypass -File .\tools\autopilot_dashboard.ps1 -RepoRoot ." },
        @{ name = "Docker ps"; cmd = "docker ps" },
        @{ name = "Docker stats"; cmd = "docker stats" }
      )
    }
  }

  Write-Host "[DEBUG] Preparing to write status.json" -ForegroundColor Cyan
  $outFile = Join-Path $outAbs "status.json"
  $status | ConvertTo-Json -Depth 10 | Set-Content -Path $outFile -Encoding UTF8
  Write-Host "Wrote: $outFile"
  exit 0
}
catch {
  Write-Host "[ERROR] $($_.Exception.Message)" -ForegroundColor Red
  Write-Host $_.ScriptStackTrace -ForegroundColor Yellow
  exit 1
}
