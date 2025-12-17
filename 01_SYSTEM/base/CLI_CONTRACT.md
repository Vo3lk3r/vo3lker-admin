# CLI Contract (VO3LK3R)

This repository provides an offline ingest pipeline.

## Canonical Windows Commands

Use the repo-local venv Python.

- Recommended daily command (uses connector config if present):
  - `\.\.venv\Scripts\python.exe -m src.ingest`

- Run ingest:
  - `.\.venv\Scripts\python.exe -m src.ingest --connectors telegram`

- Override defaults (examples):
  - `\.\.venv\Scripts\python.exe -m src.ingest --connectors telegram --no-zip --debug-paths`

- Disable ZIP generation:
  - `.\.venv\Scripts\python.exe -m src.ingest --connectors telegram --no-zip`

- Explicit SSOT root (recommended for tests/sandbox runs):
  - `.\.venv\Scripts\python.exe -m src.ingest --connectors telegram --ssot-root output\ssot_test`

- Deterministic inbox/outbox overrides (single connector only):
  - `.\.venv\Scripts\python.exe -m src.ingest --source telegram --inbox .\data\inbox\telegram --outbox .\data\outbox\telegram`

## Ingest Flags

### Connector Profiles (Config)

Ingest can run with zero flags by using a deterministic config file.

Files:

- Tracked template: `01_SYSTEM/base/CONNECTOR_CONFIG.template.json`
- Local runtime override (gitignored): `01_SYSTEM/base/CONNECTOR_CONFIG.json`

Rules:

- `"<auto>"` means resolved at runtime.
- Relative paths are resolved relative to repo root.

Precedence (merge order):

1) CLI flags
2) `CONNECTOR_CONFIG.json`
3) Template defaults

### Connector Selection

- `--connectors <csv>`
  - Comma-separated connector list.
  - Example: `--connectors telegram,email`

- If `--connectors` is omitted, ingest uses `enabled_connectors` from config.

- `--source <csv>`
  - Alias for `--connectors` (compatibility).
  - Do not pass both `--connectors` and `--source`.

### ZIP Control

- `--zip`
  - Force enable ZIP creation (overrides config).

- `--no-zip`
  - Disable ZIP creation (overrides config).

### Debug Paths (Privacy)

- `--debug-paths`
  - Include absolute paths in manifests (overrides config).

- `--no-debug-paths`
  - Exclude absolute paths in manifests (overrides config).

### Inbox/Outbox Overrides (Deterministic)

These overrides require exactly one connector.

- `--inbox <path>`
- `--outbox <path>`

Example:

- `.\.venv\Scripts\python.exe -m src.ingest --source telegram --inbox .\data\inbox\telegram --outbox .\data\outbox\telegram`

### SSOT Target

- `--ssot-root <path>`
  - Sets where register writes go.
  - Registers are written to: `<ssot-root>/registers/*.csv`

If `--ssot-root` is not provided, selection is:

1) If `VO3LK3R_HOME` is set: `$VO3LK3R_HOME/01_SYSTEM`
2) Else if Windows path exists: `C:\Users\volke\Vo3lk3r\01_SYSTEM`
3) Else fallback: `<repo-root>/01_SYSTEM`

### Idempotency & Targeting

Ingest creates a per-message outbox marker file:

- `data/outbox/<connector>/<message_id>/.processed.json`

Default behavior:

- If the marker exists, the message is **skipped** (status `skipped`, error `already_processed`).

Flags:

- `--reprocess`: re-run processing even if `.processed.json` exists
- `--skip-processed`: skip processing when `.processed.json` exists (overrides config)
- `--only <message_id>`: process exactly one message id
- `--limit <n>`: process at most `n` messages (across selected connectors)

## Deterministic Ingest Notes

- Files are processed from the inbox, then moved to `_processed/`.
- Rerunning ingest will typically produce no results if nothing new is in the inbox.
