param(
  [string]$Root = "",
  [switch]$SkipLive
)

$ErrorActionPreference = "Stop"

$runner = Join-Path $PSScriptRoot "secrets_audit_daily.ps1"
if (!(Test-Path -LiteralPath $runner)) { throw "Runner not found: $runner" }
if ([string]::IsNullOrWhiteSpace($Root)) {
  $Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
}

$args = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $runner, "-Roots", $Root)
if ($SkipLive) { $args += "-SkipLive" }

& pwsh @args
$code = $LASTEXITCODE

Write-Host "RUN_EXIT=$code"
if ($code -ne 0) {
  Write-Host "Daily run reported gate failure (expected when findings > 0 or live check fails)."
  exit $code
}
Write-Host "Daily run passed."
exit 0
