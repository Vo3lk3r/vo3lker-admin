[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$OutputRoot = "",
  [switch]$IncludeDocs
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
  if (Test-Path -LiteralPath (Join-Path $Workspace "04_OUTPUT\output")) {
    $OutputRoot = Join-Path $Workspace "04_OUTPUT\output\task_logs\openai_migration"
  } else {
    $OutputRoot = Join-Path $Workspace "output\task_logs\openai_migration"
  }
}

New-Item -ItemType Directory -Path $OutputRoot -Force | Out-Null

$ts = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$runDir = Join-Path $OutputRoot ("openai_migration_" + $ts)
New-Item -ItemType Directory -Path $runDir -Force | Out-Null

$scanRoots = @(
  (Join-Path $Workspace "tools"),
  (Join-Path $Workspace "01_CORE"),
  (Join-Path $Workspace "05_SCRIPTS")
) | Where-Object { Test-Path -LiteralPath $_ }
if ($IncludeDocs) {
  $scanRoots += @((Join-Path $Workspace "docs") | Where-Object { Test-Path -LiteralPath $_ })
}

$globArgs = @("-g", "*.py", "-g", "*.ps1", "-g", "*.js", "-g", "*.ts", "-g", "*.json", "-g", "*.md", "-g", "*.yaml", "-g", "*.yml")

function Run-RgJson([string]$pattern) {
  $args = @("--hidden", "--glob", "!.git", "-n", "-S", "--json", "-e", $pattern) + $globArgs + $scanRoots
  $raw = & rg @args 2>$null
  if ($LASTEXITCODE -gt 1) { throw "rg failed for pattern: $pattern" }
  $rows = @()
  foreach ($line in $raw) {
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    $obj = $line | ConvertFrom-Json -Depth 20
    if ($obj.type -eq "match") {
      $p = $obj.data.path.text
      $pNorm = ($p -replace '/', '\').ToLowerInvariant()
      if ($pNorm -like "*\tools\openai\migration_preflight.ps1") { continue }
      if ($pNorm -like "*\docs\openai_gpt54_migration_de.md") { continue }
      $rows += [ordered]@{
        path = $p
        line = [int]$obj.data.line_number
        text = $obj.data.lines.text.Trim()
      }
    }
  }
  return $rows
}

$findings = [ordered]@{
  chat_completions = Run-RgJson -pattern "(chat/completions|/v1/chat/completions|client\.chat\.completions)"
  responses_api = Run-RgJson -pattern "(/v1/responses|client\.responses\.create|responses\.create\()"
  old_models = Run-RgJson -pattern "\b(gpt-5\.2|gpt-4\.1|gpt-4\.1-mini|o3|o4-mini)\b"
  gpt54 = Run-RgJson -pattern "\bgpt-5\.4\b"
  risky_sampling_params = Run-RgJson -pattern "\b(temperature|top_p|logprobs)\b"
  reasoning_effort = Run-RgJson -pattern "reasoning\.effort|reasoning\s*[:=]\s*\{"
}

$summary = [ordered]@{
  generated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  run_dir = $runDir
  counts = [ordered]@{
    chat_completions = @($findings.chat_completions).Count
    responses_api = @($findings.responses_api).Count
    old_models = @($findings.old_models).Count
    gpt54 = @($findings.gpt54).Count
    risky_sampling_params = @($findings.risky_sampling_params).Count
    reasoning_effort = @($findings.reasoning_effort).Count
  }
}

$recommendations = @()
if ($summary.counts.chat_completions -gt 0) {
  $recommendations += "Migrate chat/completions calls to /v1/responses."
}
if ($summary.counts.old_models -gt 0) {
  $recommendations += "Replace old model ids with GPT-5.4 mapping guidance."
}
if ($summary.counts.risky_sampling_params -gt 0 -and $summary.counts.reasoning_effort -gt 0) {
  $recommendations += "Review sampling params with reasoning.effort; temperature/top_p/logprobs are only valid with effort=none."
}
if (@($recommendations).Count -eq 0) {
  $recommendations += "No obvious GPT-5.4 migration blockers detected in scanned paths."
}

$report = [ordered]@{
  summary = $summary
  recommendations = $recommendations
  findings = $findings
}

$jsonPath = Join-Path $runDir "report.json"
$mdPath = Join-Path $runDir "report.md"
$latestPath = Join-Path $OutputRoot "latest.json"

$report | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $jsonPath -Encoding UTF8

$md = @()
$md += "# OpenAI GPT-5.4 Migration Preflight"
$md += ""
$md += "- Generated (UTC): $($summary.generated_at_utc)"
$md += "- Workspace: $Workspace"
$md += "- Run Dir: $runDir"
$md += ""
$md += "## Counts"
$md += "- chat_completions: $($summary.counts.chat_completions)"
$md += "- responses_api: $($summary.counts.responses_api)"
$md += "- old_models: $($summary.counts.old_models)"
$md += "- gpt-5.4: $($summary.counts.gpt54)"
$md += "- risky_sampling_params: $($summary.counts.risky_sampling_params)"
$md += "- reasoning_effort: $($summary.counts.reasoning_effort)"
$md += ""
$md += "## Recommendations"
foreach ($r in $recommendations) { $md += "- $r" }
$md += ""
$md += "## Top Findings"
foreach ($k in @("chat_completions", "old_models", "risky_sampling_params")) {
  $md += "- $k"
  $top = @($findings[$k] | Select-Object -First 10)
  foreach ($row in $top) {
    $md += "  - $($row.path):$($row.line) -> $($row.text)"
  }
}
$md | Set-Content -LiteralPath $mdPath -Encoding UTF8

[ordered]@{
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  latest_run_dir = $runDir
  report_json = $jsonPath
  report_md = $mdPath
} | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $latestPath -Encoding UTF8

[ordered]@{
  run_dir = $runDir
  report_json = $jsonPath
  report_md = $mdPath
  latest = $latestPath
} | ConvertTo-Json -Depth 8
