\
param(
  [Parameter(Mandatory=$true)][string]$Target
)
$ErrorActionPreference = "Stop"
$src = Join-Path $PSScriptRoot "..\payload\01_SYSTEM\CO_WORKER"
$dst = Join-Path $Target "01_SYSTEM\CO_WORKER"

Write-Host "Installing Co-Worker patch to: $dst"
New-Item -ItemType Directory -Force -Path $dst | Out-Null
Copy-Item -Recurse -Force -Path $src\* -Destination $dst
Write-Host "Done."
Write-Host "Test:"
Write-Host "  python $dst\08_RUNNER\run_pipeline.py --input $dst\08_RUNNER\product_draft.sample.json --outdir $dst\99_OUT"
