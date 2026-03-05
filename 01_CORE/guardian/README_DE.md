# VO3LK3R Guardian XOmega - Core

Dieses Modul erzwingt Policy-as-Code fuer sichere lokale Ausfuehrung in:
`C:\Users\volke\Vo3lk3r`

## Sicherheitsmodell

- Sandbox-Containment: Pfade muessen innerhalb des Sandbox-Roots bleiben.
- Netzwerk standardmaessig aus.
- Destruktive Aktionen nur mit Token `APPROVE_DESTRUCTIVE_STEP`.
- Allowlist-only fuer Aktionen.
- Schutz sensibler Pfade (`01_SYSTEM\SECRETS`, `.git`, `.env`, `id_rsa`, `*.pem`).
- Jede Entscheidung wird als Audit-Event geloggt (allow/block + reason).

## Dateien

- `guardian_policy.json`: zentrale Sicherheitsrichtlinie
- `action_allowlist.json`: erlaubte Aktionen
- `path_guard.py`: kanonische Pfadpruefung inkl. Traversal/Symlink-Escape-Schutz
- `guardian_engine.py`: Action/Path-Validierung und Logging
- `violations.json`: strukturierte Verstossliste
- `logs/guardian.log`: JSONL-Auditlog

## Nutzung (Python)

```python
from guardian.guardian_engine import validate_path, validate_action

result_path = validate_path(r"C:\Users\volke\Vo3lk3r\04_OUTPUT")
result_action = validate_action("backup", {"path": r"C:\Users\volke\Vo3lk3r\04_OUTPUT"}, "")
```

Alle Antworten enthalten:
- `allowed`: `True/False`
- `reason`: technische Begruendung

## Blockiert / Erlaubt

Blockiert werden insbesondere:
- Aktionen ausserhalb der Allowlist
- Netzwerk-Aktionen bei `network_default = off`
- Destruktive Aktionen ohne Token
- Pfade ausserhalb des Sandbox-Roots
- Traversal (`..`) und Symlink-Escape
- Deny-Pattern-Befehle (`rm`, `del`, `rmdir`, `diskpart`, usw.)
- Zugriffe auf `protected_paths`

Erlaubt werden nur Aktionen/Pfade, die alle Policy-Pruefungen bestehen.

## Freigabe fuer destruktive Schritte

Destruktive Schritte sind standardmaessig blockiert. Freigabe nur mit:

`APPROVE_DESTRUCTIVE_STEP`

Der Token muss als `approval_token` uebergeben werden.

## Quarantine Mode

Wenn `quarantine_enabled = true`, gilt ein haerteres Profil:

- Nur `healthcheck`, `backup`, `trust_report` sind erlaubt.
- Alle anderen Aktionen werden geblockt und als Violation protokolliert.
- Destruktive Aktionen sind immer blockiert (Token wird ignoriert).
- Pfadregeln bleiben unveraendert aktiv (Sandbox + protected_paths).

Toggle per PowerShell:

- `05_SCRIPTS\vo3lkr_quarantine_on.ps1`
- `05_SCRIPTS\vo3lkr_quarantine_off.ps1`

## Logs und Evidence Packs

- Guardian Log:
  - `01_CORE\guardian\logs\guardian.log`
- Verstossliste:
  - `01_CORE\guardian\violations.json`
- Preflight Report:
  - `01_CORE\guardian\logs\preflight_report.json`
- Evidence Packs:
  - `04_OUTPUT\evidence_packs\GUARDIAN\...`
