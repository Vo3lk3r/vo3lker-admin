Param(
  [string]$RepoRoot = "C:\\Users\\volke\\Vo3lk3r\\02_PROJECTS\\vo3lkr-setup-check"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$env:VO3LK3R_SETUP_CHECK_ROOT = $RepoRoot

python -m venv .venv
.\.venv\Scripts\activate
pip install -U pip
pip install "mcp[cli]"

python .\server.py
