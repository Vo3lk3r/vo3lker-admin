 = Join-Path  '..\vo3lkr_observability_nextsteps_bundle\patches'
 = Join-Path  '01_dashboard_metrics_router.patch'
 = [System.IO.Path]::GetFileNameWithoutExtension()
 = Join-Path
. (Join-Path  'ps_helpers.ps1')
 = ReadRaw -Path
 = EnsureLf -Text
WriteUtf8 -Path  -Text
Write-Host  Sanitized patch written to
