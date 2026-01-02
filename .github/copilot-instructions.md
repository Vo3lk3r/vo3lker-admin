# Copilot Instructions for vo3lkr-setup-check

This codebase is a **multi-phase automation orchestrator** for setup verification, content pipelines, and system state management—primarily in PowerShell with Python task modules.

## Architecture Overview

**Command Hub**: [vo3lkr.ps1](../vo3lkr.ps1) (3000+ lines)
- Main entry point supporting 8 commands: `audit`, `bootstrap`, `verify`, `autopilot`, `paths`, `cleanup`, `doctor`, `help`
- **Autopilot** is the most complex: orchestrates verify → ingest → content_build → case_pack → compliance_snapshot → statepack in a single stepped pipeline
- Uses step tracking with timestamps, exit codes, and error accumulation for crash analysis

**Python Task Layer**: [src/](../src/)
- `automation.py`: File processing with denylist enforcement (exclude `.venv`, `output`, `.git`, `__pycache__`, `backup`)
- `case_pack.py` (1100+ lines): CSV-driven evidence collection, zip bundling, manifest generation
- `compliance/`: Snapshot utilities for audit state
- Tests use [conftest.py](../conftest.py) to ensure `import src.*` works repo-wide

## 01_SYSTEM/ Structure (Single Source of Truth for Governance)

**Purpose**: Centralized governance, state tracking, and configuration—separate from code repository

### Folder Layout
```
01_SYSTEM/
├── base/                          # Bootstrap-generated foundation docs
│   ├── CONNECTOR_CONFIG.json       # Config template for ingest connectors
│   ├── BASE_SYSTEM.md              # Mission, operating rules, goals
│   ├── ROADMAP.md                  # 30/90/180-day roadmap
│   ├── KPI.md                      # KPI definitions + targets
│   └── tasks_backlog.md            # Backlog tasks
├── config/                         # Runtime configuration (created on demand)
│   └── autopilot.json              # Autopilot pipeline flags + settings
├── registers/                      # CSV register files (SSOT for state tracking)
│   ├── autopilot_runs.csv          # Run history: run_id, ts, status, counts
│   ├── legal_cases.csv             # Case tracking (migration-safe schema)
│   ├── deadlines.csv               # Deadline tracking
│   └── tasks.csv                   # Task queue
├── schemas/                        # JSON Schema files paired w/ registers
│   ├── autopilot_runs.schema.json  # Validates CSV header + field types
│   ├── legal_cases.schema.json
│   ├── deadlines.schema.json
│   └── tasks.schema.json
└── cases/                          # Case folders (evidence + artifacts)
    └── <CASE_ID>/                  # Per-case directory (e.g., TEST-001/)
```

### Key Patterns

**Register-Schema Pairing** (enforce integrity):
- Every `.csv` MUST have paired `.schema.json` with `required` fields matching header
- `ensure_csv_has_columns()` in `case_pack.py`: migration-safe (never overwrites, extends only)
- Schema `required` field order MUST match CSV header order (validated by `audit` command)
- Example: `autopilot_runs.csv` header → `autopilot_runs.schema.json.required`

**Config Merging** (CLI wins):
- `01_SYSTEM/config/autopilot.json` sets defaults (ingest, verify, daily flags, etc)
- CLI flags (`-Verify`, `-SkipDaily`, etc) override config values
- See `Invoke-Autopilot` function in vo3lkr.ps1: "Parse flags and merge with config"

**Bootstrap Initialization**:
- `pwsh .\vo3lkr.ps1 bootstrap` creates all folders, base docs, registers, and schemas
- Repo baseline in `01_SYSTEM/registers/` (tracked in git as safeguard)
- Global SSOT synced on each `audit` run (repo → `<Vo3lk3r>\01_SYSTEM\`)

**Run History Tracking**:
- `autopilot_runs.csv` appended on every autopilot execution
- Columns: `run_id`, `started_at`, `finished_at`, `status`, `reason_code`, `work_done`, ingested/queued/built/casepacks/errors counts, `summary_json_rel`
- Used for reporting, trend analysis, and failure diagnostics

## Critical Workflows

### Local Verification
```powershell
# Full verify (dev): audit + venv + deps + tests + statepack
pwsh .\vo3lkr.ps1 verify

# Smoke test (isolated): in temp dir, no side effects
pwsh .\vo3lkr.ps1 verify -Smoke

# CI mode: skip venv setup, skip statepack, strict exit codes
pwsh .\vo3lkr.ps1 verify -CI -StrictGate:$true
```

### Daily Automation (Autopilot)
```powershell
# Full pipeline: verify + ingest + content ops + compliance + statepack
pwsh .\vo3lkr.ps1 autopilot -Verify -Statepack

# Content-only (no verify, no daily): just case_pack + statepack
pwsh .\vo3lkr.ps1 autopilot -SkipVerify -Content

# Generate summary reports (JSON + MD)
# Output: output/AUTOPILOT_SUMMARY.json, AUTOPILOT_SUMMARY.md
```

### Testing
```powershell
# Pytest unified runner
$py = ".\\.venv\\Scripts\\python.exe"
& $py .\tests\run.py --mode all --input data\input.txt --out output

# Modes: smoke (isolated), e2e (with main.py), all (both)
```

## Project-Specific Patterns

**Path Resolution** (conftest.py pattern):
- Repo root MUST be first in `sys.path` so `import src.*` works
- Relative paths resolve to `ssot_root` first, then project root (see `case_pack.py`)

**Denylist for Input Processing** (automation.py):
- Hard-coded deny set: `output`, `out`, `backup`, `.venv`, `__pycache__`, `.git`
- Any input path matching these is rejected with exit code 1
- Override via environment: `VO3LK3R_PATCH_MAX_MB` (default 25MB size guard for patches/)

**Exit Codes**:
- 0 = success (or no input found)
- 1 = critical failure (denylist, missing config, bootstrap failure)
- 2 = partial success (some files skipped due to IO errors)
- Autopilot merges all step statuses into single exit code

**CSV & Manifest Patterns** (case_pack.py):
- `ensure_csv_has_columns()`: migration-safe header extension (never overwrites, validates required prefix)
- Evidence files get SHA256 manifest at `data/input.manifest.sha256`
- Zips are timestamped and tracked in exports/

**Monkeypatching in Tests** (test_automation_denylist.py):
- Use `monkeypatch.setattr('src.automation.Path.read_text', fake_read_text)` to inject faults
- Validate both success path AND error recovery

## Key Integration Points

1. **GitHub Actions** (.github/workflows/): audit, test, backup-and-audit, secret-scan
2. **01_SYSTEM** (governance): registers, schemas, config, cases, and planning docs
3. **Exports** (exports/): statepack & supportpack ZIP outputs with manifests

## Commands Not in Help (Undocumented Features)

- `pwsh .\vo3lkr.ps1 doctor`: Diagnostic checks, outputs DOCTOR_SUMMARY.json
- `pwsh .\vo3lkr.ps1 paths`: Print resolved paths for statepack/supportpack
- PowerShell `-CI` flag: suppresses interactive features, hardens exit codes

## Common Gotchas

1. **Line Endings**: Normalized to LF via .gitattributes; don't assume CRLF
2. **Venv Python**: Always use `$venvPython` variable from `Get-VenvPythonPath`, never bare `python`
3. **Denylist Scope**: denylist applies only to automation.py input scanning, not all file operations
4. **Config Merging**: Autopilot flags override 01_SYSTEM/config/autopilot.json values
5. **Supportpack Logic**: Only created when step fails; includes full logs and summary report
6. **Schema Order**: Schema `required` fields MUST match CSV header column order exactly (not just membership)

## For New Code

- Add Python modules under `src/` and import as `from src.<module> import ...`
- Use `pathlib.Path` consistently (no string paths in core logic)
- Log to stdout (INFO) and stderr (ERROR) via handler split in case_pack.py pattern
- Tests must work with `conftest.py` path setup; never assume relative imports without root in sys.path
- New registers MUST include paired schema with matching `required` fields in exact order
- Use `ensure_csv_has_columns()` for safe header extension (never breaks existing data)
