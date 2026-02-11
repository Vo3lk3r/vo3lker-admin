# 08 Command Queue (append-only)

| ID | Loop | Command | Category | Allowlist | Risk | Scope | Status | Result |
|---|---|---|---|---|---|---|---|---|
| 001 | 0 | `Get-Location` | INSPECT | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 002 | 0 | `Get-ChildItem -Name` | INSPECT | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 003 | 0 | `git status --short --branch` | GIT_READ | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 004 | 0 | `if (Test-Path docs/codex) { Get-ChildItem docs/codex -Recurse -Name }` | INSPECT | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 005 | 0 | `Get-Content README.md -TotalCount 220` | INSPECT | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 006 | 0 | `Get-Content docs/TESTING.md -TotalCount 260` | INSPECT | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 007 | 0 | `rg -n "pytest|unittest|nox|vo3lkr\.ps1|setup_check|mcp_server" README.md docs -S` | INSPECT | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 008 | 0 | `python --version` | INSPECT | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 009 | 0 | `node --version` | INSPECT | ALLOWED | LOW | IN-REPO | DENIED | session policy denied |
| 010 | 0 | `npm --version` | INSPECT | ALLOWED | LOW | IN-REPO | DENIED | session policy denied |
| 011 | 0 | `git --version` | INSPECT | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 012 | 0 | `rg --version` | INSPECT | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 013 | 1 | `\.venv\Scripts\python.exe -m pytest -q` | TEST | ALLOWED | MED | IN-REPO | EXECUTED | FAIL (exit 1) |
| 014 | 1 | `New-Item -ItemType Directory -Force -Path docs/codex, docs/codex/playbooks` | DOC | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 015 | 1 | `Set-Content docs/codex/* (SSOT bootstrap files)` | DOC | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 016 | 1 | `git status --short --branch` | GIT_READ | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
| 017 | 1 | `git diff --name-status` | GIT_READ | ALLOWED | LOW | IN-REPO | EXECUTED | OK |
