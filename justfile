# Vo3lkr Development Justfile
# Install just: https://github.com/casey/just

set windows-shell := ["powershell.exe", "-NoLogo", "-Command"]

# Default command: list all recipes
default:
    @just --list

# Run the system doctor / setup check
doctor:
    ./vo3lkr.ps1 doctor

# Run the verification pipeline (SkipStatepack and CI mode for speed)
verify:
    ./vo3lkr.ps1 verify -SkipStatepack -CI

# Run full audit
audit:
    ./vo3lkr.ps1 audit

# Start the MCP server
mcp:
    python src/mcp_server.py

# Start Docker infrastructure (Prometheus, Grafana, Redis, etc.)
up:
    docker-compose up -d

# Stop Docker infrastructure
down:
    docker-compose down

# Run all tests
test:
    pytest tests/

# Run linting and formatting (Ruff)
quality:
    ruff check . --fix
    ruff format .

# Run type checking (MyPy)
types:
    mypy src/

# Launch the dashboard
dashboard:
    ./vo3lkr.ps1 start-dashboard

# Clear all caches (LLM, Semantic, Hash)
clear-cache:
    @if (Test-Path .cache) { Remove-Item -Recurse -Force .cache; Write-Host "Caches cleared." -ForegroundColor Green } else { Write-Host "No cache directory found." }
