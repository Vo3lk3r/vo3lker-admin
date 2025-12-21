# Repo Inventory

## Top-Level Layout
- `.github/` — repo rules, Copilot guidance, CI workflows (ci.yml, release.yml).
- `01_SYSTEM/` — SSOT config and registers (e.g., `config/autopilot.json`, `registers/` CSVs).
- `data/` — default automation inputs (`input.txt`, inbox/outbox mailboxes).
- `docs/` — runbooks and generated audit notes.
- `output/` — main runtime artifacts (reports, manifests, dashboards, autopilot outputs; gitignored).
- `out/` — PDF outputs from ReportLab flows; timestamped files; gitignored.
- `exports/` — published zip bundles (statepacks, casepacks, supportpacks); gitignored.
- `reports/` — generated reports/dashboards; gitignored.
- `backup/` — optional backup artifacts; gitignored.
- `src/` — Python sources (automation, autopilot helpers, packs, ingest, templates).
- `templates/` — PDF JSON templates.
- `tests/` — smoke suites (PowerShell) and Python validation harness.
- `tools/` — operational PowerShell scripts (ops, dashboards, releases, smokes).
- `vo3lkr.ps1` / `check.ps1` — top-level PowerShell entrypoints.

## Entry Points
- PowerShell: `vo3lkr.ps1` (autopilot/verify/ops pipeline), `check.ps1` (system check), `tools/ci_smoke.ps1`, `tools/ops.ps1`, `tools/supportpack.ps1`, `tests/*.ps1` smokes (statepack, casepack, ops lite, ops standard, letters).
- Python CLIs: `main.py` (text ➜ report/zip automation), `src/vo3lkr_template_pdf.py` (template PDFs), `src/make_pdf.py` (PDF smoke), `tests/run.py` (unified pytest entry), `src/compliance_snapshot.py` (compliance export), `src/case_pack.py` (casepack builder), `src/daily.py` (daily digest), `src/ingest.py` (message ingest).

## Produced Artifacts (gitignored by default)
- `output/` — automation reports, manifests, autopilot summaries/dashboards, smoke outputs.
- `out/` — PDFs rendered from templates or smoke generators.
- `exports/` — `VO3LK3R_STATEPACK_*.zip`, `CASEPACK_*.zip`, `SUPPORTPACK_*.zip`.
- `reports/` — scheduled dashboards or run reports.
- Evidence manifests (`*.manifest.json/.sha256`) written next to primary artifacts.
