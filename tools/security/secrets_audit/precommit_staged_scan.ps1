param(
  [string]$ConfigPath = "$PSScriptRoot\patterns.json"
)

$ErrorActionPreference = "Stop"

if (!(Test-Path -LiteralPath $ConfigPath)) {
  Write-Host "patterns.json missing: $ConfigPath"
  exit 2
}

$config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
$includeExt = @($config.includeExtensions | ForEach-Object { "$_".ToLowerInvariant() })

function Get-Sha256([string]$s) {
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try {
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($s)
    return (($sha.ComputeHash($bytes) | ForEach-Object { $_.ToString("x2") }) -join "")
  }
  finally {
    $sha.Dispose()
  }
}

$staged = @(& git diff --cached --name-only --diff-filter=ACM)
if (-not $staged -or $staged.Count -eq 0) {
  Write-Host "No staged files."
  exit 0
}

$violations = New-Object System.Collections.Generic.List[object]

foreach ($rel in $staged) {
  if ([string]::IsNullOrWhiteSpace($rel)) { continue }
  $path = (Resolve-Path -LiteralPath $rel -ErrorAction SilentlyContinue)
  if (-not $path) { continue }

  $ext = [System.IO.Path]::GetExtension($path.Path).ToLowerInvariant()
  if ($includeExt -notcontains $ext) { continue }

  try {
    $content = Get-Content -LiteralPath $path.Path -Raw -ErrorAction Stop
  }
  catch { continue }
  if ($null -eq $content -or $content.Contains([char]0)) { continue }

  foreach ($rule in $config.rules) {
    $regex = [System.Text.RegularExpressions.Regex]::new($rule.regex)
    foreach ($m in $regex.Matches($content)) {
      $val = $m.Value
      $masked = if ($val.Length -gt 10) { $val.Substring(0, 4) + "…" + $val.Substring($val.Length - 4, 4) } else { "…masked…" }
      $violations.Add([pscustomobject]@{
          rule   = $rule.name
          file   = $path.Path
          masked = $masked
          sha256 = (Get-Sha256 $val)
        })
    }
  }
}

if ($violations.Count -gt 0) {
  Write-Host "Secret-like staged content detected:"
  $violations | Select-Object rule, file, masked, sha256 | Format-Table -AutoSize | Out-String | Write-Host
  Write-Host "Commit blocked. Rotate/revoke first, then remove secrets from staged files."
  exit 10
}

Write-Host "Staged secrets scan passed."
exit 0

