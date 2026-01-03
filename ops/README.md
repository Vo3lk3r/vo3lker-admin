# Ops Utilities

## repo_hygiene.ps1

Purpose:
- Moves artifact folders (reports/out/output/exports/backup) to an external archive folder (timestamped)
- Runs `git clean -fdX` (ignored-only) when executed
- Writes a hygiene report to `out\ops\hygiene_report_*.txt`

### Usage

Dry-run (recommended):
pwsh -NoProfile -ExecutionPolicy Bypass -File .\ops\repo_hygiene.ps1

Execute (moves + clean):
pwsh -NoProfile -ExecutionPolicy Bypass -File .\ops\repo_hygiene.ps1 -Execute

Execute + Git GC:
pwsh -NoProfile -ExecutionPolicy Bypass -File .\ops\repo_hygiene.ps1 -Execute -DoGitGc

### Notes
- Default archive location: %USERPROFILE%\Vo3lk3r\_ARCHIVE\vo3lkr-setup-check
- The script refuses to archive into the repo root.
