param(
  [switch]$SkipPipInstall
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
. (Join-Path $ScriptDir "control_center_runtime.ps1")

$result = Initialize-ControlCenterRuntime -SkipPipInstall:$SkipPipInstall

[pscustomobject]@{
  runtime_root = $result.RuntimeRoot
  venv_python = $result.VenvPython
  requirements_file = $result.RequirementsFile
  dependency_probe = [pscustomobject]@{
    healthy = $result.Probe.Healthy
    reason = $result.Probe.Reason
    output = $result.Probe.Output
  }
} | ConvertTo-Json -Depth 5
