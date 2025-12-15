$ErrorActionPreference = "Stop"

# Always run from script directory
Set-Location -Path $PSScriptRoot

# Ensure venv exists
if (!(Test-Path ".\.venv\Scripts\python.exe")) {
  Write-Host "[INFO] Creating venv..."
  python -m venv .venv
}

# Activate + install deps
& .\.venv\Scripts\Activate.ps1 | Out-Null

Write-Host "[INFO] Installing requirements..."
python -m pip install --upgrade pip | Out-Null
pip install -r .\requirements.txt | Out-Null

# Run generator (choose one)
Write-Host "[INFO] Building PDF..."
python .\src\make_pdf.py

# Export
$exportDir = "C:\Users\volke\Vo3lk3r\09_EXPORT\PDF"
New-Item -ItemType Directory -Path $exportDir -Force | Out-Null
Copy-Item .\out\*.pdf $exportDir -Force

Write-Host "[OK] Export done -> $exportDir"
