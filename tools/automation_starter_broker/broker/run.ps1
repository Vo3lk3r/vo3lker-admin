param(
  [int]$Port = 8787
)

# Start the broker locally.
# Install deps:
#   pip install fastapi uvicorn pydantic
# Run:
#   powershell -ExecutionPolicy Bypass -File broker\run.ps1

$ErrorActionPreference = "Stop"

Write-Host "Starting Vo3lk3r Broker on http://127.0.0.1:$Port"
python -m uvicorn broker.app:app --host 127.0.0.1 --port $Port --log-level info
