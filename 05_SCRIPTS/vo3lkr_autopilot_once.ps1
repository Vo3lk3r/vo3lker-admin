param(
  [string]$QueueFile = "",
  [string]$TrustFile = "",
  [string]$RunnersFile = ""
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$AutopilotRoot = Join-Path $Root "01_CORE\autopilot"
$LogFile = Join-Path $Root "01_CORE\monitoring\logs\autopilot.log"

function Resolve-Python {
  $pythonCore = "C:\Users\volke\AppData\Local\Python\pythoncore-3.14-64\python.exe"
  if (Test-Path $pythonCore) { return [pscustomobject]@{ Exe = $pythonCore; Prefix = @() } }

  $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
  if ($pythonCmd) { return [pscustomobject]@{ Exe = $pythonCmd.Source; Prefix = @() } }

  $pyCmd = Get-Command py -ErrorAction SilentlyContinue
  if ($pyCmd) { return [pscustomobject]@{ Exe = $pyCmd.Source; Prefix = @("-3") } }

  throw "Python nicht gefunden."
}

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $LogFile) | Out-Null
if (-not (Test-Path $LogFile)) { New-Item -ItemType File -Path $LogFile | Out-Null }

$python = Resolve-Python
$script = Join-Path $AutopilotRoot "run_once.py"
$queueArg = if ($QueueFile) { $QueueFile } else { Join-Path $Root "01_CORE\queue\queue.json" }
$trustArg = if ($TrustFile) { $TrustFile } else { Join-Path $Root "01_CORE\trust\trust.json" }
$runnersArg = if ($RunnersFile) { $RunnersFile } else { Join-Path $Root "01_CORE\runners\runners.json" }

$argsList = @(
  $script,
  "--queue-file", $queueArg,
  "--trust-file", $trustArg,
  "--runners-file", $runnersArg
)

try {
  $output = & $python.Exe @($python.Prefix) @argsList
  $exitCode = $LASTEXITCODE
  Add-Content -Path $LogFile -Value "$(Get-Date -Format o) autopilot_once exit=$exitCode queue=$queueArg"
  $output
  exit $exitCode
} catch {
  Add-Content -Path $LogFile -Value "$(Get-Date -Format o) autopilot_once error=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
