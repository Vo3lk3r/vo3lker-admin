[CmdletBinding()]
param(
  [string]$Workspace = ""
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Resolve-WorkspaceRoot {
  param([string]$RequestedRoot)

  $candidates = New-Object System.Collections.Generic.List[string]
  if (-not [string]::IsNullOrWhiteSpace($RequestedRoot)) {
    $candidates.Add($RequestedRoot) | Out-Null
  }
  if (-not [string]::IsNullOrWhiteSpace($env:VO3LKR_ROOT)) {
    $candidates.Add($env:VO3LKR_ROOT) | Out-Null
  }
  $candidates.Add($PSScriptRoot) | Out-Null
  if (([string]$PSScriptRoot) -match '\\\.codex\\\.sandbox\\cwd\\' -and (Test-Path -LiteralPath "C:\Users\volke\Vo3lk3r\01_CORE" -PathType Container)) {
    $candidates.Add("C:\Users\volke\Vo3lk3r") | Out-Null
  }

  foreach ($candidate in $candidates) {
    if ([string]::IsNullOrWhiteSpace($candidate)) { continue }
    try {
      $resolved = (Resolve-Path -LiteralPath $candidate -ErrorAction Stop).Path
      if (Test-Path -LiteralPath (Join-Path $resolved "01_CORE") -PathType Container) {
        return $resolved
      }
    } catch {
      continue
    }
  }

  throw "Workspace root could not be resolved."
}

function Write-JsonFile {
  param([string]$Path, $Payload, [int]$Depth = 20)
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Force -Path $parent | Out-Null
  }
  $Payload | ConvertTo-Json -Depth $Depth | Set-Content -LiteralPath $Path -Encoding UTF8
}

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace
$dataRoot = Join-Path $Workspace "01_CORE\dev_agent\data"
$jsonPath = Join-Path $dataRoot "push_plan.json"
$mdPath = Join-Path $dataRoot "push_plan.md"

Push-Location $Workspace
try {
  $branch = (git branch --show-current).Trim()
  $remoteLines = @(git remote -v)
  $commits = @(git log --oneline -4)
} finally {
  Pop-Location
}

$payload = [pscustomobject]@{
  schema_version = "1.0.0"
  updated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  branch = $branch
  remotes = $remoteLines
  recent_commits = $commits
  push_commands = @(
    "git remote -v",
    ("git push -u origin " + $branch)
  )
  note = "Nur vorbereitet. Es wurde kein Netzwerkzugriff ausgefuehrt."
}

$md = @(
  "# VO3LK3R Push Plan",
  "",
  "- branch: $branch",
  "- note: nur vorbereitet, kein Push ausgefuehrt",
  "",
  "## Letzte Commits",
  ""
)
$md += @($commits | ForEach-Object { "- $_" })
$md += ""
$md += "## Push-Befehle"
$md += ""
$md += @($payload.push_commands | ForEach-Object { "- $_" })
$md += ""

Write-JsonFile -Path $jsonPath -Payload $payload -Depth 20
Set-Content -LiteralPath $mdPath -Encoding UTF8 -Value ($md -join "`n")
$payload | ConvertTo-Json -Depth 20
exit 0
