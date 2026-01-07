param(
  [string]$OutDir = ".\out\ops",
  [string]$RepoRoot = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# Resolve RepoRoot
$repoRoot = if ($RepoRoot) {
  (Resolve-Path -LiteralPath $RepoRoot).Path
}
else {
  (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
}

# Resolve OutDir as full path
$outDir = if ([System.IO.Path]::IsPathRooted($OutDir)) {
  $OutDir
}
else {
  Join-Path $repoRoot $OutDir
}

# Ensure out dir exists
if (-not (Test-Path -LiteralPath $outDir)) {
  New-Item -ItemType Directory -Force -Path $outDir | Out-Null
}

function Try-Run([scriptblock]$sb) {
  try { & $sb } catch { $null }
}

# ollama ps (string)
$ollamaPs = Try-Run { (ollama ps | Out-String).TrimEnd() }
if ([string]::IsNullOrWhiteSpace($ollamaPs)) {
  $ollamaPs = "ollama ps nicht verfügbar oder keine aktiven Modelle."
}

# GPU short (string)
$nvidia = Try-Run {
  (nvidia-smi --query-gpu=name, memory.total, memory.used, utilization.gpu, pstate, power.draw --format=csv, noheader, nounits | Out-String).TrimEnd()
}
if ([string]::IsNullOrWhiteSpace($nvidia)) {
  $nvidia = "nvidia-smi nicht verfügbar."
}

# RAM
$os = Get-CimInstance Win32_OperatingSystem
$ramTotalGb = [math]::Round($os.TotalVisibleMemorySize / 1024 / 1024, 2)
$ramFreeGb = [math]::Round($os.FreePhysicalMemory / 1024 / 1024, 2)

# top processes
$top = Get-Process | Sort-Object CPU -Descending | Select-Object -First 8 Name, Id, CPU, WorkingSet

$obj = [ordered]@{
  timestamp     = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
  ollama_ps     = $ollamaPs
  nvidia_smi    = $nvidia
  ram_total_gb  = $ramTotalGb
  ram_free_gb   = $ramFreeGb
  top_processes = $top
}

$outFile = Join-Path $outDir "status.json"
$obj | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 -Path $outFile
Write-Output $outFile
