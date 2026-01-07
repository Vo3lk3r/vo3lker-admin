Param(
  [string]$ApiUrl = $env:API_URL,
  [string]$TokenRequestPath = "token_request.json"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not $ApiUrl) { $ApiUrl = "http://127.0.0.1:8000" }
$ApiUrl = $ApiUrl.TrimEnd("/")

if (-not (Test-Path $TokenRequestPath)) {
  throw "Missing $TokenRequestPath. Create it from token_request.json.template and fill required fields (see OpenAPI TokenCreateRequest)."
}

$headers = @{
  "Content-Type" = "application/json"
}

if ($env:X_API_KEY_ID -and $env:X_API_KEY_SECRET) {
  $headers["x-api-key-id"] = $env:X_API_KEY_ID
  $headers["x-api-key-secret"] = $env:X_API_KEY_SECRET
}

$body = Get-Content $TokenRequestPath -Raw

$resp = Invoke-RestMethod "$ApiUrl/auth/token" -Method POST -Headers $headers -Body $body

# Common token field names
$token = $null
if ($resp.access_token) { $token = $resp.access_token }
elseif ($resp.token) { $token = $resp.token }
elseif ($resp.jwt) { $token = $resp.jwt }

if (-not $token) {
  Write-Host "Token response:"
  $resp | ConvertTo-Json -Depth 12 | Write-Host
  throw "Could not find token field (access_token/token/jwt) in response."
}

$env:AUTH_BEARER = $token
Write-Host "AUTH_BEARER set for this PowerShell session."
