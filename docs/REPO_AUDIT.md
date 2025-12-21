# Repo Audit

## Findings (by severity)
- P1 — Unbounded directory scans can recurse into outputs: `src/automation.py:186-189` resolves any folder (including `output/`, `out/`, `.venv/`, `backup/`) and processes all `*.txt`, risking self-ingest and large runs. **Fix:** add default denylist for generated dirs or require an explicit `--allow-generated` switch before scanning them.
- P1 — Per-file I/O errors abort the run: `src/automation.py:206-210` wraps only UTF-8 decode errors; permission/locking/long-path errors raise and bypass exit codes 0/1/2/3. **Fix:** catch `OSError` around file reads and return a structured skip with reason and exitcode 2.
- P2 — Report duration is cumulative, not per-file: `src/automation.py:206-208` records elapsed time since start for every report, so `Duration ms` misstates per-file timing. **Fix:** measure per-file elapsed or rename field to `Elapsed since start`.
- P2 — Command injection surface in test harness: `tests/test_compliance_snapshot.py:116` builds a command string and shells it via `os.system(" ".join(cmd))`. **Fix:** switch to `subprocess.run(cmd, check=True)` to avoid shell parsing.
- P2 — Placeholder TODO shipped: `tools/daily_run.ps1:113` still emits `"TODO: build a prioritized list"` when no next actions are present. **Fix:** replace with meaningful default guidance or suppress.

## Secrets / PII quick scan
- Pattern scan (`token|apikey|secret|Authorization:|BEGIN PRIVATE KEY`) found only token placeholders and template utilities; no live secrets detected.

## Tests & CI status
- CI workflow `.github/workflows/ci.yml` runs `tests/statepack_smoke.ps1` and `tests/casepack_smoke.ps1` on Windows + Ubuntu.
- Additional local smokes: `tests/ops_lite_smoke.ps1`, `tests/ops_smoke.ps1`, `tests/letter_smoke.ps1`, `tests/config_overlay_smoke.ps1`, `tests/daily_smoke.ps1`, plus Python runner `tests/run.py` (modes smoke/e2e/all).
- Newer regression tests (e.g., `tests/test_exitcode_propagation.py`, `tests/test_dashboard_html.py`, `tests/test_legacy_refs.py`) are not wired into CI yet.

## Coverage gaps
- Automation CLI (`main.py` / `src/automation.py`) not exercised in CI; UTF-8 skips and exit codes are unverified in pipelines.
- PDF flows (`src/vo3lkr_template_pdf.py`, `src/make_pdf.py`) and ReportLab rendering are untested in CI.
- Ops and daily pipelines rely on PowerShell smokes; Python-level units for packs/ingest/daily are sparse.
- Compliance snapshot uses `os.system` in tests, limiting robustness against path quoting and injection.
