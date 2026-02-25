param(
  [string[]]$Roots = @("$env:USERPROFILE\Desktop", "$env:USERPROFILE\Documents", "$env:USERPROFILE\Downloads", (Resolve-Path ".").Path),
  [string]$ConfigPath = "$PSScriptRoot\patterns.json",
  [string]$OutDir = "$PSScriptRoot\reports"
)

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
if (!(Test-Path $ConfigPath)) { throw "patterns.json not found at $ConfigPath" }

$config = Get-Content $ConfigPath -Raw | ConvertFrom-Json
$maxBytes = [int64]$config.maxFileSizeMB * 1MB

function Get-Sha256([string]$s) {
  $sha = [System.Security.Cryptography.SHA256]::Create()
  $bytes = [System.Text.Encoding]::UTF8.GetBytes($s)
  ($sha.ComputeHash($bytes) | ForEach-Object { $_.ToString("x2") }) -join ""
}

function Is-ExcludedPath([string]$path) {
  foreach ($d in $config.excludeDirs) {
    if ($path -match [Regex]::Escape($d).Replace("\\\\","\")) { return $true }
  }
  return $false
}

function Is-BinaryLike([string]$content) {
  if ($null -eq $content) { return $true }
  return $content.Contains([char]0)
}

$findings = New-Object System.Collections.Generic.List[object]

foreach ($root in $Roots) {
  if (!(Test-Path $root)) { continue }

  Get-ChildItem -Path $root -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
    $file = $_
    if (Is-ExcludedPath $file.FullName) { return }
    if ($file.Length -gt $maxBytes) { return }

    $ext = $file.Extension.ToLowerInvariant()
    if ($config.includeExtensions -notcontains $ext) { return }

    try { $content = Get-Content -LiteralPath $file.FullName -Raw -ErrorAction Stop }
    catch { return }
    if (Is-BinaryLike $content) { return }
    if ($null -eq $content) { $content = "" }

    foreach ($rule in $config.rules) {
      $regex = [System.Text.RegularExpressions.Regex]::new($rule.regex)
      $matches = $regex.Matches($content)
      foreach ($m in $matches) {
        $val = $m.Value
        $hash = Get-Sha256 $val
        $masked = if ($val.Length -gt 10) { $val.Substring(0,4) + "…" + $val.Substring($val.Length-4,4) } else { "…masked…" }

        $findings.Add([pscustomobject]@{
          rule       = $rule.name
          file       = $file.FullName
          length     = $val.Length
          masked     = $masked
          sha256     = $hash
          modifiedAt = $file.LastWriteTimeUtc.ToString("o")
        })
      }
    }
  }
}

$ts = Get-Date -Format "yyyy-MM-dd__HHmmss"
$outFile = Join-Path $OutDir ("{0}__secrets_findings.json" -f $ts)
$findings | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $outFile -Encoding UTF8

# Also write a deduped index (sha256 -> files)
$index = $findings | Group-Object sha256 | ForEach-Object {
  [pscustomobject]@{
    sha256 = $_.Name
    rule   = ($_.Group | Select-Object -First 1).rule
    masked = ($_.Group | Select-Object -First 1).masked
    files  = ($_.Group | Select-Object -ExpandProperty file | Sort-Object -Unique)
    count  = $_.Count
  }
}
$idxFile = Join-Path $OutDir ("{0}__secrets_index.json" -f $ts)
$index | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $idxFile -Encoding UTF8

$statusFile = Join-Path $OutDir ("{0}__secrets_status.json" -f $ts)
$status = [pscustomobject]@{
  timestamp_utc   = (Get-Date).ToUniversalTime().ToString("o")
  status          = if ($findings.Count -eq 0) { "pass" } else { "fail" }
  pass            = ($findings.Count -eq 0)
  findings_count  = $findings.Count
  findings_report = $outFile
  index_report    = $idxFile
}
$status | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $statusFile -Encoding UTF8

Write-Host "DONE."
Write-Host ("Findings: {0}" -f $findings.Count)
Write-Host ("Report:    {0}" -f $outFile)
Write-Host ("Index:     {0}" -f $idxFile)
Write-Host ("Status:    {0}" -f $statusFile)

if ($findings.Count -gt 0) { exit 10 }
exit 0
