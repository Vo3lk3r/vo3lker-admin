# Secrets Rotation Playbook

## Scope
- API keys, tokens, credentials, and signing secrets.

## Standard Rotation Flow
1. Identify secret and verify owner.
2. Generate replacement secret in target backend.
3. Deploy updated secret to runtime environment.
4. Validate service health after rollout.
5. Revoke previous secret and confirm deactivation.
6. Record rotation timestamp and operator in audit log.

## Emergency Rotation Flow
1. Trigger incident and classify severity.
2. Rotate all secrets in compromised blast radius.
3. Revoke and invalidate all prior credentials.
4. Run post-rotation verification checks.
5. Publish incident summary with remediation actions.

## Controls
- Break-glass access is time-bound and audited.
- Stale-secret alerting must remain enabled.
- Rotation evidence must be attached to monthly hygiene report.

## Incident Hotfix Checklist
1. Revoke all leaked credentials immediately (do not wait for normal rotation cycle).
2. Regenerate credentials in provider consoles and store only in secret backend or local `.env`.
3. Remove local temporary secret files (for example `output/autopilot/youtube_client.local.json`).
4. Ensure build context excludes secrets (`.dockerignore` must include `.env`, `.env.*`, key files).
5. Validate compose/runtime without printing resolved env values to logs.
6. Run `python tools/secret_incident_scan.py` and archive JSON/MD evidence in `output/audit/`.
7. Perform post-rotation health checks for all affected integrations.
