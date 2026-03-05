# SECURITY - VO3LK3R CONTROL CENTER v4

## Sandbox

- Root: `C:\Users\volke\Vo3lk3r`
- Kein Zugriff außerhalb des Roots.
- Alle Dateipfade werden serverseitig gegen den Sandbox-Root validiert.

## Netzwerk

- Bind nur auf `127.0.0.1`.
- Keine externen Calls.

## Secrets

- Keine Secret-Werte in Logs/API-Ausgaben.
- Nur Schluesselnamen, keine Werte.

## Allowlist Modell

- Actions deny-by-default.
- Zulässige Actions aus `data\policy.yaml` + `data\allowlist_actions.json`.
- Action-Ausführung nur aus `scripts\actions\`.

## Approval Gate

- Token: `APPROVE_DESTRUCTIVE_STEP`
- Destructive Actions und Patch-Rollback blockiert ohne Token.

## Trust Gate

- SSOT: `data\trust.json`
- Trust-Thresholds steuern Autonomie.
- `/api/trust/recompute` schreibt Audit + Trust-Log.

## Patch Engine

- Patchsets nur unter `01_CORE\patchsets\`.
- Manifest-Validierung erzwingt Sandbox-Pfade.
- Audit-Events in `logs\patch.log` und `logs\audit.log`.

## Auditierbarkeit

- Zentrale Logs: `audit.log`, `actions.log`, `queue.log`, `trust.log`, `patch.log`.
- Self-heal und Scheduler behalten eigene Logs.
