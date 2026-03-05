param(
  [Parameter(Mandatory = $true)]
  [ValidateSet("apply", "rollback")]
  [string]$Mode,

  [Parameter(Mandatory = $true)]
  [string]$PatchId,

  [string]$ApprovalToken = ""
)

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
$MonitoringRoot = Join-Path $Root "01_CORE\monitoring"
$LogsDir = Join-Path $MonitoringRoot "logs"
$PatchLog = Join-Path $LogsDir "patch.log"
$PortFile = Join-Path $LogsDir "port.txt"

$port = 8787
if (Test-Path $PortFile) {
  $raw = (Get-Content $PortFile -ErrorAction SilentlyContinue).Trim()
  if ($raw -match "^\d+$") { $port = [int]$raw }
}

$body = @{ patch_id = $PatchId; approval_token = $ApprovalToken } | ConvertTo-Json
$url = "http://127.0.0.1:$port/api/patch/$Mode"

try {
  $res = Invoke-RestMethod -Method Post -Uri $url -ContentType "application/json" -Body $body -TimeoutSec 20
  Add-Content -Path $PatchLog -Value "$(Get-Date -Format o) action=patch_$Mode patch_id=$PatchId exit=$($res.exit_code) ok=$($res.ok)"
  $res | ConvertTo-Json -Depth 8
  if ($res.ok) { exit 0 }
  exit 1
} catch {
  Add-Content -Path $PatchLog -Value "$(Get-Date -Format o) action=patch_$Mode patch_id=$PatchId error=$($_.Exception.Message)"
  Write-Error $_.Exception.Message
  exit 1
}
