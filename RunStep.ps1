function RunStep {
  param(
    [Parameter(Mandatory=$true)][string]$Name,
    [Parameter(Mandatory=$true)][string]$Script,
    [Parameter()][string[]]$Args = @(),
    [Parameter()][string]$LogPath = ".\output\GATE.log"
  )

  if (-not (Test-Path $Script)) { throw "RunStep: Script not found: $Script" }

  New-Item -ItemType Directory -Force -Path (Split-Path $LogPath -Parent) | Out-Null

  Write-Host "`n== $Name ==" -ForegroundColor Cyan

  # Debug: Print Args parameter
  Write-Host "Args: $Args" -ForegroundColor Yellow
  Write-Host "Args Count: $($Args.Count)" -ForegroundColor Yellow

  $cmd = @("pwsh","-NoProfile","-ExecutionPolicy","Bypass","-File",$Script) + $Args

  # Debug: Print constructed command
  Write-Host ("Constructed CMD: " + ($cmd -join " ")) -ForegroundColor Green

  & $cmd[0] @($cmd[1..($cmd.Count-1)]) 2>&1 |
    Tee-Object -FilePath $LogPath -Append | Out-Host

  if ($LASTEXITCODE -ne 0) {
    throw "$Name failed with exit code $LASTEXITCODE (see $LogPath)"
  }
}
