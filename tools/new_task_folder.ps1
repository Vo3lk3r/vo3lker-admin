# Creates a new task folder with templates (PowerShell)
param(
  [Parameter(Mandatory=$true)][string]$Title,
  [string]$Root = ".",
  [string]$Date = (Get-Date -Format "yyyy-MM-dd"),
  [string]$OutDir = "docs/tasks"
)

$slug = $Title.ToLower() -replace "[^a-z0-9]+","-" -replace "^-|-$",""
$path = Join-Path $Root (Join-Path $OutDir ("{0}__{1}" -f $Date, $slug))
New-Item -ItemType Directory -Force -Path $path | Out-Null

@"
# TASK TICKET

Ziel:
Scope:
DoD:
Priorität:
Deadline:
Risiko:
Gates:
Inputs:
Outputs:
"@ | Set-Content -Encoding UTF8 (Join-Path $path "TASK_TICKET.md")

@"
# REVIEW REPORT

Was geändert:
Warum:
Tests:
Risiken:
Rollback:
Next:
"@ | Set-Content -Encoding UTF8 (Join-Path $path "REVIEW_REPORT.md")

Write-Host "Created task folder:" $path
