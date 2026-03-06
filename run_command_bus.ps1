[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)][ValidateSet("enqueue", "enqueue-dispatch", "dispatch-next", "snapshot")][string]$Command,
  [string]$Task = "",
  [ValidateSet("B", "C")][string]$Mode = "B",
  [string]$RequestedBy = "operator",
  [string]$Note = "",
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

$Workspace = Resolve-WorkspaceRoot -RequestedRoot $Workspace

$packRoot = Join-Path $Workspace "01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1"
if (-not (Test-Path -LiteralPath $packRoot -PathType Container)) {
  throw "Missing runner pack root: $packRoot"
}

$pythonExe = $null
if (-not [string]::IsNullOrWhiteSpace($env:VO3LKR_PYTHON) -and (Test-Path $env:VO3LKR_PYTHON)) {
  $pythonExe = $env:VO3LKR_PYTHON
} else {
  $winVenv = Join-Path $packRoot ".venv\Scripts\python.exe"
  $posixVenv = Join-Path $packRoot ".venv\bin\python.exe"
  if (Test-Path $winVenv) { $pythonExe = $winVenv }
  elseif (Test-Path $posixVenv) { $pythonExe = $posixVenv }
  else {
    $py = Get-Command python -ErrorAction SilentlyContinue
    if (-not $py) { throw "Python not found. Provide VO3LKR_PYTHON or create .venv via scripts\\bootstrap.ps1." }
    $pythonExe = "python"
  }
}

$argsList = @("-m", "command_bus", "--workspace-root", $Workspace, $Command)
if ($Command -in @("enqueue", "enqueue-dispatch")) {
  if ([string]::IsNullOrWhiteSpace($Task)) {
    throw "Task is required for enqueue."
  }
  $argsList += @("--task", $Task, "--mode", $Mode, "--requested-by", $RequestedBy)
  if (-not [string]::IsNullOrWhiteSpace($Note)) {
    $argsList += @("--note", $Note)
  }
}

Push-Location $packRoot
$pythonPathParts = @(
  (Join-Path $Workspace "01_CORE"),
  $packRoot
)
$pythonPathParts += @($env:PYTHONPATH) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
$previousPythonPath = $env:PYTHONPATH
$env:PYTHONPATH = ($pythonPathParts -join [IO.Path]::PathSeparator)
try {
  & $pythonExe @argsList
  exit $LASTEXITCODE
} finally {
  $env:PYTHONPATH = $previousPythonPath
  Pop-Location
}
