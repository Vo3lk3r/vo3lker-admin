param(
  [string]$FindingsFile = "",
  [string]$QuarantineDir = "$PSScriptRoot\quarantine",
  [switch]$Apply
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$reportsDir = Join-Path $PSScriptRoot "reports"

if ([string]::IsNullOrWhiteSpace($FindingsFile)) {
  $latest = Get-ChildItem -LiteralPath $reportsDir -File -Filter "*__secrets_findings.json" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
  if (-not $latest) { throw "No findings report found in $reportsDir" }
  $FindingsFile = $latest.FullName
}

if (-not (Test-Path -LiteralPath $FindingsFile)) {
  throw "Findings file not found: $FindingsFile"
}

$findings = Get-Content -LiteralPath $FindingsFile -Raw | ConvertFrom-Json
if (-not $findings) {
  Write-Host "No findings in report."
  exit 0
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$qRoot = Join-Path $QuarantineDir $timestamp
New-Item -ItemType Directory -Force -Path $qRoot | Out-Null

$actions = New-Object System.Collections.Generic.List[object]
$uniqueFiles = @($findings | Select-Object -ExpandProperty file -Unique)

foreach ($file in $uniqueFiles) {
  if (-not (Test-Path -LiteralPath $file)) { continue }

  # Safety: only operate inside repo root.
  $full = [System.IO.Path]::GetFullPath($file)
  if (-not $full.StartsWith($repoRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    $actions.Add([pscustomobject]@{
        file   = $full
        action = "skip_outside_repo"
      })
    continue
  }

  $rel = $full.Substring($repoRoot.Length).TrimStart("\", "/")
  $dest = Join-Path $qRoot $rel
  $destDir = Split-Path -Parent $dest
  New-Item -ItemType Directory -Force -Path $destDir | Out-Null

  $ext = [System.IO.Path]::GetExtension($full).ToLowerInvariant()
  $replacement = if ($ext -eq ".log") {
    "[REDACTED] Secret-bearing log quarantined at $timestamp UTC=$(Get-Date -Format o)"
  }
  elseif ($ext -eq ".env") {
    "# REDACTED: secret-bearing .env quarantined at $timestamp`n# Keep secrets only in vault/KeePassXC."
  }
  else {
    "[REDACTED] File quarantined at $timestamp UTC=$(Get-Date -Format o)"
  }

  $actions.Add([pscustomobject]@{
      file        = $full
      rel         = $rel
      quarantine  = $dest
      replacement = $replacement
      action      = "quarantine_and_replace"
    })

  if ($Apply) {
    Move-Item -LiteralPath $full -Destination $dest -Force
    Set-Content -LiteralPath $full -Value $replacement -Encoding UTF8
  }
}

$planPath = Join-Path $qRoot "cleanup_plan.json"
$actions | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $planPath -Encoding UTF8

Write-Host "FINDINGS_FILE=$FindingsFile"
Write-Host "ACTIONS=$($actions.Count)"
Write-Host "QUARANTINE_DIR=$qRoot"
Write-Host "PLAN_PATH=$planPath"
if (-not $Apply) {
  Write-Host "MODE=DRY_RUN (use -Apply to execute)"
  exit 0
}

Write-Host "MODE=APPLY completed"
exit 0

