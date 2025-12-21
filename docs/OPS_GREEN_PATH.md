# Ops Green Path (one-click)

## Setup
- Python venv: `python -m venv .venv`
- Install deps: `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`
- Optional: refresh submodules/configs if present.

## Quick Check (fast)
- CI smoke (Windows/Linux equivalent): `pwsh -NoProfile -ExecutionPolicy Bypass -File tools/ci_smoke.ps1`
- Ops lite smoke: `pwsh -NoProfile -ExecutionPolicy Bypass -File tests\ops_lite_smoke.ps1`

## Full Ops Run
- Standard path: `pwsh -NoProfile -ExecutionPolicy Bypass -File tools\ops.ps1 -Mode standard`
- Time-boxed/CI-friendly: `pwsh -NoProfile -ExecutionPolicy Bypass -File tools\ops.ps1 -Mode lite -SkipDaily`
- Outputs land in `output/ops/ops_<ts>.json`; emitted machine line `OPS_REPORT_PATH=...`.

## PDF and Automation Quick Actions
- PDF template: `.\.venv\Scripts\python.exe .\src\vo3lkr_template_pdf.py --template behoerde --templates-dir templates --out out`
- Automation report: `.\.venv\Scripts\python.exe .\main.py --input data\input.txt --out output --zip`

## Failure Handling (where to look)
- Latest ops report: `Get-ChildItem output/ops -File | Sort-Object LastWriteTime -Descending | Select-Object -First 1`
- Autopilot summary/dashboard: `output/autopilot_scheduled/LAST_SUMMARY.json` and `LAST_DASHBOARD.html`
- Smoke logs: outputs referenced by `PREFLIGHT_REPORT_PATH=`, `STATEPACK_PATH=`, `CASEPACK_PATH=`, `OPS_REPORT_PATH=` in console output.

## Three quick diagnostics
1) Re-run ops lite for repro: `pwsh -NoProfile -ExecutionPolicy Bypass -File tools\ops.ps1 -Mode lite -SkipDaily -Strict`
2) Verify automation only: `.\.venv\Scripts\python.exe .\main.py --input data\input.txt --out output`
3) Inspect last failing summary: `Get-Content output/autopilot_scheduled/LAST_SUMMARY.json -Encoding utf8`
