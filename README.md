# vo3lkr-setup-check

## Quick verify
- Lokal: `pwsh -NoProfile -ExecutionPolicy Bypass -File tools/ci_smoke.ps1`
- CI: GitHub Actions Workflow `.github/workflows/ci.yml` (läuft auf master push/PR)
Automatischer System- & Dev-Check für das Vo3lk3r-Setup.

## Line Endings
Line endings are normalized to LF via `.gitattributes`. Do not rely on CRLF.

## Checks
- Python / pip
- Node / npm
- Git
- VS Code Extensions (Basis)
- Ordnerstruktur
- Guardrail: `patches/` is enforced to stay small (verify/audit fails if any file exceeds 25MB; override via `VO3LK3R_PATCH_MAX_MB`).

## Nutzung
- PowerShell: `.\check.ps1`

## Quickstart (Python)

Run the minimal automation from the project root:

```
.\.venv\Scripts\python.exe .\main.py
```

- Input file: `data/input.txt` (must exist, UTF-8)
- Output directory: `output/` (created at runtime if missing)

The command writes a timestamped report file `output/report_YYYY-MM-DD_HHMMSS.txt` containing a header, project root path, character and line counts, and the first 200 characters as preview.

## E2E (Automation + Smoke)

From the project root (PowerShell):

```
$py = ".\\.venv\\Scripts\\python.exe"
& $py .\main.py --input data\input.txt --out output
& $py .\tests\run.py --mode e2e --input data\input.txt --out output
```

## Tests (unified runner)

Use the consolidated test entrypoint:

```
$py = ".\\.venv\\Scripts\\python.exe"
& $py .\tests\run.py --mode all --input data\input.txt --out output
```

Modes:
- `smoke`: isolated test (temporary project root)
- `e2e`: runs `main.py` in the workspace and validates the generated report
- `all`: runs `smoke` + `e2e`
## Development

### Setup (Windows / PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt -r requirements-dev.txt
```

### Tests

```powershell
py -m pytest -q
```
