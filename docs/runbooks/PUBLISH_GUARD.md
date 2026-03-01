# PUBLISH GUARD

## Purpose
Block accidental public publishing.

## Rule
- If `PUBLISH_GUARD=ON` and `ALLOW_PUBLIC_PUBLISH!=ON` then block with exit code `9`.

## Start/Use
- `.\scripts\publish-guard.ps1`

## Stop
- Not a daemon. It runs once and exits.

## Troubleshooting
- If blocked, check env values from loader.
- Keep `PUBLISH_GUARD=ON` by default.
- Only set `ALLOW_PUBLIC_PUBLISH=ON` for an explicitly approved one-time run.

## Logs
- Guard emits direct console output.
- Use `scripts/health_report.ps1` for periodic status snapshots in `logs/supervisor/`.
