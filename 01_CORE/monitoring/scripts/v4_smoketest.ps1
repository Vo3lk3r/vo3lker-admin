param()

$ErrorActionPreference = "Stop"

$Root = "C:\Users\volke\Vo3lk3r"
Set-Location $Root

pwsh -File .\01_CORE\monitoring\scripts\start_dashboard.ps1 | Out-Host
$port = (Get-Content .\01_CORE\monitoring\logs\port.txt).Trim()

try {
  $checks = @(
    "http://127.0.0.1:$port/api/status",
    "http://127.0.0.1:$port/api/trust",
    "http://127.0.0.1:$port/api/patchsets",
    "http://127.0.0.1:$port/api/audit",
    "http://127.0.0.1:$port/dashboard.html"
  )

  foreach ($url in $checks) {
    $code = & curl.exe --max-time 8 --silent --output NUL --write-out "%{http_code}" $url
    if ($LASTEXITCODE -ne 0) {
      throw "Check fehlgeschlagen: $url"
    }
    "{0} -> {1}" -f $url, $code
  }
} finally {
  pwsh -File .\01_CORE\monitoring\scripts\stop_dashboard.ps1 | Out-Host
}
