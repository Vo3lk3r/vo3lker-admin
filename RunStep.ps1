function RunStep {
  param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][string]$Script,
    [Parameter()][string[]]$Args = @(),
    [Parameter()][string]$LogPath = ".\output\GATE.log",
    [switch]$Quiet
  )

  if (-not (Test-Path $Script)) { throw "RunStep: Script not found: $Script" }

  New-Item -ItemType Directory -Force -Path (Split-Path $LogPath -Parent) | Out-Null

  if (-not $Quiet) {
    Write-Host "`n== $Name ==" -ForegroundColor Cyan
    if ($PSCmdlet.MyInvocation.BoundParameters["Verbose"] -or $PSCmdlet.MyInvocation.BoundParameters["Debug"]) {
      Write-Host ("CMD: pwsh -NoProfile -ExecutionPolicy Bypass -File $Script $Args") -ForegroundColor Green
    }
  }

  $cmd = @("pwsh", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $Script) + $Args

  & $cmd[0] @($cmd[1..($cmd.Count - 1)]) 2>&1 |
  Tee-Object -FilePath $LogPath -Append | Out-Host

  if ($LASTEXITCODE -ne 0) {
    throw "RunStep: $Name failed with exit code $LASTEXITCODE (see $LogPath)"
  }
}
