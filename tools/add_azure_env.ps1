param()
$ErrorActionPreference = 'Stop'
$repo = "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check"
$envPath = Join-Path $repo '.env'

if (-not (Test-Path -LiteralPath $envPath)) {
  New-Item -ItemType File -Path $envPath -Force | Out-Null
}

$lines = Get-Content -LiteralPath $envPath -ErrorAction SilentlyContinue
if ($null -eq $lines) { $lines = @() }

$vars = @(
  'AZURE_OPENAI_ENDPOINT',
  'AZURE_OPENAI_API_KEY',
  'AZURE_OPENAI_DEPLOYMENT',
  'AZURE_OPENAI_API_VERSION'
)

$needsHeader = -not ($lines | Where-Object { $_ -match '^#\s*Azure OpenAI' })
if ($needsHeader) {
  $lines += ''
  $lines += '# Azure OpenAI'
}

foreach ($v in $vars) {
  $exists = $lines | Where-Object { $_ -match "^\s*${v}\s*=" }
  if (-not $exists) {
    if ($v -eq 'AZURE_OPENAI_API_VERSION') {
      $lines += "$v=2024-08-01-preview"
    } else {
      $lines += "$v="
    }
  }
}

Set-Content -LiteralPath $envPath -Value $lines -Encoding utf8
Write-Host "[OK] Updated .env with Azure OpenAI placeholders."
