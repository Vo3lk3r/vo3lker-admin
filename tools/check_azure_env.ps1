param()
$ErrorActionPreference = 'Stop'
$repo = "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
$envPath = Join-Path $repo '.env'
if (-not (Test-Path -LiteralPath $envPath)) { Write-Host "[ERR] .env not found"; exit 1 }

# simple .env parser
$lines = Get-Content -LiteralPath $envPath -ErrorAction SilentlyContinue
$dict = @{}
foreach ($line in $lines) {
  if ($line -match '^\s*#' -or $line -match '^\s*$') { continue }
  if ($line -match '^\s*([^=\s]+)\s*=\s*(.*)\s*$') {
    $k = $matches[1]
    $v = $matches[2]
    # strip surrounding quotes
    if ($v -match '^("|")(.*)("|")$') { $v = $matches[2] }
    if ($v -match "^'(.*)'$") { $v = $matches[1] }
    $dict[$k] = $v
  }
}

function Mask([string]$v){
  if ([string]::IsNullOrWhiteSpace($v)) { return '<empty>' }
  if ($v.Length -le 8) { return ('*' * $v.Length) }
  return ($v.Substring(0,4) + '…' + $v.Substring($v.Length-4,4))
}

$keys = @('AZURE_OPENAI_ENDPOINT','AZURE_OPENAI_API_KEY','AZURE_OPENAI_DEPLOYMENT','AZURE_OPENAI_API_VERSION')
$report = @()
foreach ($k in $keys) {
  $v = $dict[$k]
  $report += [PSCustomObject]@{ Key=$k; ValueMasked=Mask $v }
}

$report | Format-Table -AutoSize

# Validation
$errors = @()
$endpoint = $dict['AZURE_OPENAI_ENDPOINT']
$key = $dict['AZURE_OPENAI_API_KEY']
$deployment = $dict['AZURE_OPENAI_DEPLOYMENT']
$apiVersion = $dict['AZURE_OPENAI_API_VERSION']

if ([string]::IsNullOrWhiteSpace($endpoint)) { $errors += 'AZURE_OPENAI_ENDPOINT is empty' }
elseif ($endpoint -notmatch '^https://.+\.openai\.azure\.com/?$') { $errors += 'AZURE_OPENAI_ENDPOINT format looks wrong (expect https://<name>.openai.azure.com/)' }

if ([string]::IsNullOrWhiteSpace($key)) { $errors += 'AZURE_OPENAI_API_KEY is empty' }
elseif ($key -match 'placeholder|your-|sk-\.\.\.|<|>') { $errors += 'AZURE_OPENAI_API_KEY looks like a placeholder' }

if ([string]::IsNullOrWhiteSpace($deployment)) { $errors += 'AZURE_OPENAI_DEPLOYMENT is empty' }

if ([string]::IsNullOrWhiteSpace($apiVersion)) { $errors += 'AZURE_OPENAI_API_VERSION is empty' }

if ($errors.Count -gt 0) {
  Write-Host "\n[FAIL] Issues:" -ForegroundColor Yellow
  $errors | ForEach-Object { Write-Host "- $_" -ForegroundColor Yellow }
  exit 2
} else {
  Write-Host "\n[OK] Azure OpenAI env looks set." -ForegroundColor Green
}
