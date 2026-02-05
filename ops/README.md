# Ops Utilities

## Runbooks
- `ops/runbook_start_stop.md`
- `ops/runbook_backup_restore.md`
- `ops/runbook_key_rotation.md`
- `ops/runbook_incidents.md`
- `ops/runbook_rollback.md`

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

## SLO Evaluation

Generate a quick SLO status report:

python tools/slo_eval.py

Output: output/slo_eval.json

Use --strict to fail on violations:
python tools/slo_eval.py --strict

## SLO <-> Alert Mapping

See `ops/slo_alerts_map.yml` for the current mapping between SLOs and alerts.
