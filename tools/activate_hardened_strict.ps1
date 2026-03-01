[CmdletBinding()]
param(
  [string]$PythonExe = "python",
  [string]$Base = "origin/main",
  [string]$Head = "HEAD",
  [switch]$AllowGoNoGoFail
)

$ErrorActionPreference = "Stop"

$argsList = @(
  "tools/activate_hardened_strict.py",
  "--base", $Base,
  "--head", $Head,
  "--python", $PythonExe
)
if ($AllowGoNoGoFail) {
  $argsList += "--allow-go-no-go-fail"
}

& $PythonExe @argsList
exit $LASTEXITCODE
