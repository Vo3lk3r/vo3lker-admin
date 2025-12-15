# vo3lkr-setup-check

Automatischer System- & Dev-Check für das Vo3lk3r-Setup.

## Checks
- Python / pip
- Node / npm
- Git
- VS Code Extensions (Basis)
- Ordnerstruktur

## Nutzung
- PowerShell: `.\check.ps1`

## Quickstart (Python)

Run the minimal automation from the project root:

```
python main.py
```

- Input file: `data/input.txt` (must exist, UTF-8)
- Output directory: `output/` (created at runtime if missing)

The command writes a timestamped report file `output/report_YYYY-MM-DD_HHMMSS.txt` containing a header, project root path, character and line counts, and the first 200 characters as preview.
