param(
  [string]$PythonExe = ".\\.venv\\Scripts\\python.exe"
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $PythonExe)) {
  throw "Python executable not found: $PythonExe"
}

& $PythonExe -m pip freeze | Set-Content -LiteralPath requirements.lock -Encoding ascii
$hash = (Get-FileHash -Algorithm SHA256 requirements.lock).Hash
Set-Content -LiteralPath requirements.lock.sha256 -Value $hash -Encoding ascii

Write-Host "[OK] requirements.lock + requirements.lock.sha256 refreshed." -ForegroundColor Green
