param(
  [switch]$SmokeTest
)

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$menu = Join-Path $scriptDir "vo3lkr_menu.ps1"

if (-not (Test-Path -LiteralPath $menu)) {
  throw "Menu-Skript fehlt: $menu"
}

if ($SmokeTest) {
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $menu -SmokeTest
} else {
  & pwsh -NoProfile -ExecutionPolicy Bypass -File $menu
}
exit $LASTEXITCODE
