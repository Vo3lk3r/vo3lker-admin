[CmdletBinding()]
param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$DashboardBaseUrl,
  [string]$MatrixBaseUrl = $env:VO3LKR_CONTROL_MATRIX_URL
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Invoke-LocalJson {
  param([string]$Uri)
  try {
    $resp = Invoke-WebRequest -Uri $Uri -TimeoutSec 5 -UseBasicParsing
    return [pscustomobject]@{
      ok = ($resp.StatusCode -eq 200)
      status_code = [int]$resp.StatusCode
      payload = ($resp.Content | ConvertFrom-Json -Depth 30)
      error = $null
      uri = $Uri
    }
  } catch {
    return [pscustomobject]@{
      ok = $false
      status_code = $null
      payload = $null
      error = $_.Exception.Message
      uri = $Uri
    }
  }
}

if (-not $DashboardBaseUrl) {
  $portPath = Join-Path $Workspace "01_CORE\monitoring\logs\port.txt"
  if (Test-Path -LiteralPath $portPath -PathType Leaf) {
    $rawPort = (Get-Content -LiteralPath $portPath -Raw).Trim()
    if ($rawPort -match '^\d+$') {
      $DashboardBaseUrl = "http://127.0.0.1:$rawPort"
    }
  }
}

$dashboardResult = [pscustomobject]@{
  available = $false
  api_ok = $false
  uri = $null
  status_code = $null
  has_agent_kernel = $false
  root = $null
  local_tools = @()
  error = "dashboard_base_url_missing"
}

if ($DashboardBaseUrl) {
  $dashboardResponse = Invoke-LocalJson -Uri ($DashboardBaseUrl.TrimEnd("/") + "/api/dashboard")
  $dashboardObs = if ($dashboardResponse.payload -and $dashboardResponse.payload.observability) { $dashboardResponse.payload.observability } else { $null }
  $dashboardKernel = if ($dashboardObs -and $dashboardObs.agent_kernel) { $dashboardObs.agent_kernel } else { $null }
  $dashboardResult = [pscustomobject]@{
    available = $true
    api_ok = [bool]$dashboardResponse.ok
    uri = $dashboardResponse.uri
    status_code = $dashboardResponse.status_code
    has_agent_kernel = [bool]($null -ne $dashboardKernel)
    root = if ($dashboardKernel) { $dashboardKernel.root } else { $null }
    local_tools = if ($dashboardKernel) { @($dashboardKernel.local_tools) } else { @() }
    error = $dashboardResponse.error
  }
}

$matrixResult = [pscustomobject]@{
  available = $false
  api_ok = $false
  uri = $null
  status_code = $null
  has_agent_kernel = $false
  gateway_reachable = $null
  local_tools = @()
  error = if ($MatrixBaseUrl) { $null } else { "matrix_base_url_missing" }
}

if ($MatrixBaseUrl) {
  $matrixResponse = Invoke-LocalJson -Uri ($MatrixBaseUrl.TrimEnd("/") + "/api/system/observability")
  $matrixKernel = if ($matrixResponse.payload -and $matrixResponse.payload.agent_kernel) { $matrixResponse.payload.agent_kernel } else { $null }
  $matrixResult = [pscustomobject]@{
    available = $true
    api_ok = [bool]$matrixResponse.ok
    uri = $matrixResponse.uri
    status_code = $matrixResponse.status_code
    has_agent_kernel = [bool]($null -ne $matrixKernel)
    gateway_reachable = if ($matrixKernel) { $matrixKernel.gateway_reachable } else { $null }
    local_tools = if ($matrixKernel) { @($matrixKernel.local_tools) } else { @() }
    error = $matrixResponse.error
  }
}

$result = [pscustomobject]@{
  generated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $Workspace
  dashboard = $dashboardResult
  control_matrix = $matrixResult
}

$result | ConvertTo-Json -Depth 10

$dashboardOk = $dashboardResult.available -and $dashboardResult.api_ok -and $dashboardResult.has_agent_kernel
$matrixOk = (-not $matrixResult.available) -or ($matrixResult.api_ok -and $matrixResult.has_agent_kernel)

if ($dashboardOk -and $matrixOk) {
  exit 0
}
exit 1
