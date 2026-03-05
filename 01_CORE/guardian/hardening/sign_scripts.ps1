param(
  [switch]$ForceCreateCert
)

$ErrorActionPreference = "Stop"

# English comment: keep signing scope locked to local sandbox.
$SandboxRoot = "C:\Users\volke\Vo3lk3r"
$ReportFile = Join-Path $SandboxRoot "01_CORE\guardian\hardening\signing_report.json"
$LogFile = Join-Path $SandboxRoot "01_CORE\monitoring\logs\guardian_hardening.log"

function Get-OrCreateCert {
  param([switch]$ForceCreate)

  $existing = Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert |
    Sort-Object NotAfter -Descending |
    Select-Object -First 1
  if ($null -ne $existing -and -not $ForceCreate) {
    return $existing
  }

  $prompt = "No current code-signing cert found (or forced). Create self-signed cert in CurrentUser store? [y/N]"
  $answer = Read-Host $prompt
  if ($answer -notin @("y", "Y", "yes", "YES")) {
    return $null
  }

  # English comment: non-exportable cert is enough for local script signing.
  return New-SelfSignedCertificate `
    -Subject "CN=VO3LK3R Local Script Signing" `
    -CertStoreLocation "Cert:\CurrentUser\My" `
    -Type CodeSigningCert `
    -KeyExportPolicy NonExportable `
    -NotAfter (Get-Date).AddYears(2)
}

function Get-TargetScripts {
  $paths = @()
  $paths += Get-ChildItem -Path (Join-Path $SandboxRoot "05_SCRIPTS") -Filter *.ps1 -File -Recurse -ErrorAction SilentlyContinue
  $paths += Get-ChildItem -Path (Join-Path $SandboxRoot "01_CORE") -Filter *.ps1 -File -Recurse -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -match "\\scripts\\" }
  return $paths | Sort-Object FullName -Unique
}

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $ReportFile) | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $LogFile) | Out-Null

$cert = Get-OrCreateCert -ForceCreate:$ForceCreateCert
if ($null -eq $cert) {
  Write-Output "Signing skipped: no certificate selected."
  exit 1
}

$signed = @()
$failed = @()

foreach ($file in (Get-TargetScripts)) {
  try {
    $signature = Set-AuthenticodeSignature -FilePath $file.FullName -Certificate $cert -HashAlgorithm SHA256
    $ok = $signature.Status -in @("Valid", "UnknownError", "NotTrusted")
    if ($ok) {
      $signed += [ordered]@{
        file = $file.FullName
        status = $signature.Status.ToString()
      }
    } else {
      $failed += [ordered]@{
        file = $file.FullName
        status = $signature.Status.ToString()
        message = $signature.StatusMessage
      }
    }
  }
  catch {
    $failed += [ordered]@{
      file = $file.FullName
      status = "Exception"
      message = $_.Exception.Message
    }
  }
}

$report = [ordered]@{
  time = (Get-Date).ToUniversalTime().ToString("o")
  cert_subject = $cert.Subject
  cert_thumbprint = $cert.Thumbprint
  signed_count = $signed.Count
  failed_count = $failed.Count
  signed_files = $signed
  failed_files = $failed
}

($report | ConvertTo-Json -Depth 8) + "`n" | Set-Content -Path $ReportFile -Encoding utf8

$logEntry = @{
  time = (Get-Date).ToUniversalTime().ToString("o")
  event = "sign_scripts"
  signed_count = $signed.Count
  failed_count = $failed.Count
  report = $ReportFile
} | ConvertTo-Json -Compress
Add-Content -Path $LogFile -Value $logEntry -Encoding utf8

Write-Output ("Signing completed. Signed: {0}, Failed: {1}" -f $signed.Count, $failed.Count)
Write-Output ("Report: " + $ReportFile)
