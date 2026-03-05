Set-StrictMode -Version Latest

$script:ControlCenterRuntimeScriptDir = Split-Path -Parent $PSCommandPath

function Get-ControlCenterRuntimeConfig {
  param()

  $scriptDir = $script:ControlCenterRuntimeScriptDir
  $monitoringRoot = Split-Path -Parent $scriptDir
  $repoRoot = Split-Path -Parent (Split-Path -Parent $monitoringRoot)
  $runtimeRoot = Join-Path $monitoringRoot ".runtime\control_center"
  $venvRoot = Join-Path $runtimeRoot ".venv"
  $venvPython = Join-Path $venvRoot "Scripts\python.exe"
  $packagesRoot = Join-Path $runtimeRoot "packages"
  $tempRoot = Join-Path $runtimeRoot "tmp"
  $requirementsFile = Join-Path $monitoringRoot "deps\control_center.requirements.txt"

  return [pscustomobject]@{
    RepoRoot = $repoRoot
    MonitoringRoot = $monitoringRoot
    RuntimeRoot = $runtimeRoot
    VenvRoot = $venvRoot
    VenvPython = $venvPython
    PackagesRoot = $packagesRoot
    TempRoot = $tempRoot
    RequirementsFile = $requirementsFile
  }
}

function Resolve-ControlCenterBootstrapPython {
  param()

  $pythonCore = "C:\Users\volke\AppData\Local\Python\pythoncore-3.14-64\python.exe"
  if (Test-Path $pythonCore) {
    return [pscustomobject]@{ Exe = $pythonCore; Prefix = @() }
  }

  $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
  if ($pythonCmd) {
    return [pscustomobject]@{ Exe = $pythonCmd.Source; Prefix = @() }
  }

  $pyCmd = Get-Command py -ErrorAction SilentlyContinue
  if ($pyCmd) {
    return [pscustomobject]@{ Exe = $pyCmd.Source; Prefix = @("-3") }
  }

  throw "Python nicht gefunden. Erwartet: py -3, python im PATH oder pythoncore-3.14-64."
}

function Get-ControlCenterPythonEnvironment {
  param(
    [Parameter(Mandatory = $true)]
    [string]$RepoRoot,
    [Parameter(Mandatory = $true)]
    [string]$MonitoringRoot,
    [string]$PackagesRoot
  )

  $pythonPathEntries = @()
  if ($PackagesRoot) {
    $pythonPathEntries += $PackagesRoot
  }
  $pythonPathEntries += @($RepoRoot, "$($RepoRoot)\01_CORE", $MonitoringRoot)

  return @{
    PYTHONNOUSERSITE = "1"
    PIP_DISABLE_PIP_VERSION_CHECK = "1"
    PYTHONPATH = ($pythonPathEntries -join ";")
  }
}

function Invoke-ControlCenterPython {
  param(
    [Parameter(Mandatory = $true)]
    [string]$Exe,
    [Parameter(Mandatory = $true)]
    [string[]]$Arguments,
    [hashtable]$Environment = @{}
  )

  $previous = @{}
  try {
    foreach ($key in $Environment.Keys) {
      $previous[$key] = [Environment]::GetEnvironmentVariable($key, "Process")
      [Environment]::SetEnvironmentVariable($key, [string]$Environment[$key], "Process")
    }
    $result = & $Exe @Arguments 2>&1
    $exitCode = $LASTEXITCODE
  } finally {
    foreach ($key in $Environment.Keys) {
      [Environment]::SetEnvironmentVariable($key, $previous[$key], "Process")
    }
  }

  return [pscustomobject]@{
    Output = (($result | Out-String).Trim())
    ExitCode = $exitCode
  }
}

function Repair-ControlCenterRuntimePermissions {
  param(
    [Parameter(Mandatory = $true)]
    [string]$Path
  )

  if (-not (Test-Path $Path)) {
    return
  }

  $repairOutput = & icacls $Path /reset /T /C 2>&1
  $repairExitCode = $LASTEXITCODE
  if ($repairExitCode -ne 0) {
    throw "Berechtigungen fuer die Control-Center-Runtime konnten nicht repariert werden. $(($repairOutput | Out-String).Trim())"
  }
}

function Resolve-ControlCenterRuntime {
  param()

  $config = Get-ControlCenterRuntimeConfig
  $environment = Get-ControlCenterPythonEnvironment -RepoRoot $config.RepoRoot -MonitoringRoot $config.MonitoringRoot -PackagesRoot $config.PackagesRoot

  return [pscustomobject]@{
    Config = $config
    IsProvisioned = (Test-Path $config.VenvPython)
    Launcher = [pscustomobject]@{
      Exe = $config.VenvPython
      Prefix = @()
      Environment = $environment
    }
  }
}

function Test-ControlCenterDependencyStack {
  param(
    [Parameter(Mandatory = $true)]
    [object]$Launcher
  )

  if (-not (Test-Path $Launcher.Exe)) {
    return [pscustomobject]@{
      Healthy = $false
      Reason = "isolated_runtime_missing"
      Output = $Launcher.Exe
    }
  }

  $probeArgs = @() + $Launcher.Prefix + @(
    "-c",
    @'
import importlib.metadata as m
from fastapi import FastAPI
from pydantic import BaseModel
from pydantic_core import __version__ as pydantic_core_version
from uvicorn.config import Config
required = ""
for item in (m.requires("pydantic") or []):
    if "pydantic-core" in item.lower():
        required = item
        break
print("ok")
print(f"fastapi={m.version('fastapi')}")
print(f"pydantic={m.version('pydantic')}")
print(f"pydantic_core={pydantic_core_version}")
print(f"uvicorn={m.version('uvicorn')}")
print(f"pydantic_core_requirement={required}")
print(f"symbols={FastAPI.__name__},{BaseModel.__name__},{Config.__name__}")
'@
  )

  try {
    $probeResult = Invoke-ControlCenterPython -Exe $Launcher.Exe -Arguments $probeArgs -Environment $Launcher.Environment
    $result = $probeResult.Output
    $exitCode = $probeResult.ExitCode
  } catch {
    return [pscustomobject]@{
      Healthy = $false
      Reason = "isolated_runtime_probe_exception"
      Output = $_.Exception.Message
    }
  }

  if ($exitCode -eq 0) {
    return [pscustomobject]@{
      Healthy = $true
      Reason = "isolated_runtime_ready"
      Output = (($result | Out-String).Trim())
    }
  }

  return [pscustomobject]@{
    Healthy = $false
    Reason = "isolated_runtime_import_failed"
    Output = (($result | Out-String).Trim())
  }
}

function Initialize-ControlCenterRuntime {
  param(
    [switch]$SkipPipInstall
  )

  $config = Get-ControlCenterRuntimeConfig
  $bootstrap = Resolve-ControlCenterBootstrapPython
  New-Item -ItemType Directory -Force -Path $config.RuntimeRoot | Out-Null
  New-Item -ItemType Directory -Force -Path $config.TempRoot | Out-Null
  New-Item -ItemType Directory -Force -Path $config.PackagesRoot | Out-Null

  $bootstrapEnvironment = @{
    TMP = $config.TempRoot
    TEMP = $config.TempRoot
    PIP_DISABLE_PIP_VERSION_CHECK = "1"
  }

  if (-not (Test-Path $config.VenvPython)) {
    $venvArgs = @() + $bootstrap.Prefix + @("-m", "venv", $config.VenvRoot)
    $venvResult = Invoke-ControlCenterPython -Exe $bootstrap.Exe -Arguments $venvArgs -Environment $bootstrapEnvironment
    if ($venvResult.ExitCode -ne 0) {
      if ($SkipPipInstall) {
        $fallbackArgs = @() + $bootstrap.Prefix + @("-m", "venv", "--without-pip", $config.VenvRoot)
        $venvResult = Invoke-ControlCenterPython -Exe $bootstrap.Exe -Arguments $fallbackArgs -Environment $bootstrapEnvironment
      }
      if ($venvResult.ExitCode -ne 0) {
        throw "Erstellen der Control-Center-Runtime fehlgeschlagen. $($venvResult.Output)"
      }
    }
    Repair-ControlCenterRuntimePermissions -Path $config.VenvRoot
  }

  if (-not $SkipPipInstall) {
    if (-not (Test-Path $config.RequirementsFile)) {
      throw "Requirements-Datei fehlt: $($config.RequirementsFile)"
    }

    Get-ChildItem -Path $config.PackagesRoot -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force -Path $config.PackagesRoot | Out-Null
    $installArgs = @() + $bootstrap.Prefix + @(
      "-m", "pip", "install",
      "--upgrade",
      "--target", $config.PackagesRoot,
      "--requirement", $config.RequirementsFile
    )
    $installResult = Invoke-ControlCenterPython -Exe $bootstrap.Exe -Arguments $installArgs -Environment $bootstrapEnvironment
    if ($installResult.ExitCode -ne 0) {
      throw "Installation der Control-Center-Dependencies fehlgeschlagen. $($installResult.Output)"
    }
    Repair-ControlCenterRuntimePermissions -Path $config.PackagesRoot
  }

  $runtime = Resolve-ControlCenterRuntime
  $probe = Test-ControlCenterDependencyStack -Launcher $runtime.Launcher

  return [pscustomobject]@{
    RuntimeRoot = $config.RuntimeRoot
    VenvPython = $config.VenvPython
    RequirementsFile = $config.RequirementsFile
    Probe = $probe
  }
}
