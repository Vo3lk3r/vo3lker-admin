param()
$ErrorActionPreference = 'Stop'
$repo = "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
$envPath = Join-Path $repo '.env'

if (-not (Test-Path -LiteralPath $envPath)) {
  Write-Host "[ERR] .env not found: $envPath" -ForegroundColor Red
  exit 1
}

# load .env into process env (without printing values)
$lines = Get-Content -LiteralPath $envPath -ErrorAction SilentlyContinue
foreach ($line in $lines) {
  if ($line -match '^\s*#' -or $line -match '^\s*$') { continue }
  if ($line -match '^\s*([^=\s]+)\s*=\s*(.*)\s*$') {
    $k = $matches[1]
    $v = $matches[2]
    if ($v -match '^("|")(.*)("|")$') { $v = $matches[2] }
    if ($v -match "^'(.*)'$") { $v = $matches[1] }
    if ($k) { [System.Environment]::SetEnvironmentVariable($k, $v, 'Process') }
  }
}

$endpoint = $env:AZURE_OPENAI_ENDPOINT
$key = $env:AZURE_OPENAI_API_KEY
$deployment = $env:AZURE_OPENAI_DEPLOYMENT
$apiVersion = $env:AZURE_OPENAI_API_VERSION

if (-not $endpoint -or -not $key -or -not $deployment) {
  Write-Host "[ERR] Missing AZURE_OPENAI_* variables." -ForegroundColor Red
  exit 2
}
if (-not $apiVersion) { $apiVersion = '2024-08-01-preview' }

$body = @{
  messages = @(
    @{ role = 'user'; content = 'ping' }
  )
  max_tokens = 5
} | ConvertTo-Json -Depth 5

function Try-Chat([string]$uri) {
  try {
    $resp = Invoke-RestMethod -Method Post -Uri $uri -Headers @{ 'api-key' = $key } -ContentType 'application/json' -Body $body
    return @{ ok = $true; resp = $resp }
  } catch {
    return @{ ok = $false; err = $_ }
  }
}

$endpointTrim = $endpoint.TrimEnd('/')
$uriA = "$endpointTrim/deployments/$deployment/chat/completions?api-version=$apiVersion"
$uriB = "$endpointTrim/openai/deployments/$deployment/chat/completions?api-version=$apiVersion"

$result = Try-Chat $uriA
if (-not $result.ok) {
  $result = Try-Chat $uriB
}

if ($result.ok) {
  $resp = $result.resp
  $id = $resp.id
  $model = $resp.model
  $content = $resp.choices[0].message.content
  Write-Host "[OK] Azure OpenAI test succeeded." -ForegroundColor Green
  Write-Host "id: $id"
  Write-Host "model: $model"
  Write-Host "sample: $content"
  exit 0
}

Write-Host "[FAIL] Azure OpenAI test failed." -ForegroundColor Yellow
Write-Host $result.err.Exception.Message
if ($result.err.ErrorDetails -and $result.err.ErrorDetails.Message) {
  Write-Host $result.err.ErrorDetails.Message
}

# Try listing deployments to help diagnose (do not print secrets)
function Try-List([string]$uri) {
  try {
    $resp = Invoke-RestMethod -Method Get -Uri $uri -Headers @{ 'api-key' = $key }
    return @{ ok = $true; resp = $resp }
  } catch {
    return @{ ok = $false; err = $_ }
  }
}

$listA = "$endpointTrim/deployments?api-version=$apiVersion"
$listB = "$endpointTrim/openai/deployments?api-version=$apiVersion"
$list = Try-List $listA
if (-not $list.ok) { $list = Try-List $listB }

if ($list.ok -and $list.resp.value) {
  Write-Host "`nDeployments found:" -ForegroundColor Cyan
  $list.resp.value | ForEach-Object { Write-Host "- $($_.name)" }
}

exit 3
