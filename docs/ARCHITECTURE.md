# Architecture & Data Flow

```mermaid
flowchart LR
    A[Autopilot (vo3lkr.ps1)] --> B[Preflight]
    B --> C[Verify]
    C --> D[Statepack]
    D --> E[Casepack]
    E --> F[Daily]
    F --> G[Supportpack]
```

## Pipelines
- Autopilot orchestrates PowerShell and Python steps (`vo3lkr.ps1`) using `01_SYSTEM/config/autopilot.json` plus optional overrides. It emits status lines and writes dashboards/summaries under `output/`.
- Preflight validates toolchain (Python, pip, Git, VS Code), folder structure, and guardrails (patch sizes).
- Verify runs automation/report generation and smoke suites (statepack/casepack/daily/supportpack as configured).
- Statepack packages repository evidence into `exports/VO3LK3R_STATEPACK_*.zip` and prints `STATEPACK_PATH=...`.
- Casepack bundles case evidence + letters into `CASEPACK_<case>_<ts>.zip` (printed as `CASEPACK_PATH=`) under `exports/` or `output/casepacks/` depending on invocation.
- Daily aggregates connector messages, SSOT changes, and optional statepack reference into `output/daily/DAILY_DIGEST.md` (+ manifests) and surfaces warnings.
- Supportpack wraps latest statepack/case artifacts for support handover and prints `SUPPORTPACK_PATH=...`.

## Data Sources
- Config: `01_SYSTEM/config/autopilot.json`, connector configs, SSOT registers in `01_SYSTEM/registers/*.csv`.
- Templates: `templates/*.json` for PDF generation; ReportLab renderers in `src/vo3lkr_template_pdf.py`.
- Ingest inputs: `data/input.txt` (automation default), `data/inbox/` + `data/outbox/` for message/case materials.
- Overrides: environment variables (e.g., `VO3LK3R_PATCH_MAX_MB`, `VO3LK3R_DEBUG_PATHS`) influence limits and path redaction.

## Outputs & Machine Lines
- `STATEPACK_PATH=<exports/VO3LK3R_STATEPACK_*.zip>` — repository snapshot zip.
- `CASEPACK_PATH=<.../CASEPACK_<case>_<ts>.zip>` — case bundle for legal/archive use.
- `DAILY_DIGEST.md` + manifests in `output/daily/` (printed by daily job; surfaced in autopilot output).
- `SUPPORTPACK_PATH=<exports/SUPPORTPACK_*.zip>` — support handover bundle.
- Automation reports: `output/report_YYYY-MM-DD_HHMMSS__*.txt` (+ optional zip) from `main.py`.
- Evidence manifests (`*.manifest.json/.sha256`) accompany each primary artifact.
