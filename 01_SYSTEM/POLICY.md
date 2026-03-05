# VO3LK3R - POLICY (Hard Rules)
Stand: 2026-03-04

## Root / Sandbox
ALLOWED_ROOT = C:\Users\volke\Vo3lk3r
DENY_OUTSIDE_ROOT = true

## Secrets (absolute Sperre)
DENY_READ_PATHS:
- C:\Users\volke\Vo3lk3r\01_SYSTEM\SECRETS\*
DENY_COPY_PATHS:
- C:\Users\volke\Vo3lk3r\01_SYSTEM\SECRETS\*
DENY_ZIP_PATHS:
- C:\Users\volke\Vo3lk3r\01_SYSTEM\SECRETS\*
DENY_COMMIT_PATTERNS:
- *.env*
- *token*
- *secret*
- id_rsa*
- *.pem
- *.pfx

## Network
NETWORK_DEFAULT = OFF
NETWORK_ALLOW_ONLY_WITH_EXPLICIT_TOKEN = true
Example approval tokens:
- NETWORK_OK:<task_id>

## Destructive commands
DESTRUCTIVE_DEFAULT = BLOCK
ALLOW_DESTRUCTIVE_ONLY_WITH_EXPLICIT_ALLOWLIST_AND_TOKEN = true

## Copy/Snapshot rules
SNAPSHOT_EXCLUDES:
- 01_SYSTEM\SECRETS\*
- 05_BACKUP\*
- 04_OUTPUT\logs\*
SNAPSHOT_BEHAVIOR:
- If copy fails: stop hard (except excluded paths)
- Always write a log to 04_OUTPUT\logs\

## Quality Gates (minimal)
- No secrets in output
- No outside-root paths
- Provide reversible steps
