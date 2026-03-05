# Guardian Integration (DE)

Dieses Verzeichnis integriert Guardian in die Ausfuehrungs-Pipeline:

- `preflight_guard.ps1`: Vorab-Pruefung vor Runs
- `runner_guard.py`: Hook fuer Runner (autopilot/workflows/monitoring)
- `evidence_builder.py`: Evidence Packs pro Guardian-Entscheidung

## Ablauf

1. Preflight prueft Sandbox-Root, Policy/Allowlist und staged Git-Changes gegen `protected_paths`.
2. Vor jedem Schritt ruft der Runner Hook:
   - `validate_action(...)`
   - `validate_path(...)` (falls `path` vorhanden)
3. Bei Block:
   - Schritt wird sofort gestoppt
   - Violation wird geschrieben
   - Evidence Pack wird gebaut
4. Bei Allow:
   - Audit-Eintrag wird geschrieben
   - Evidence Pack wird ebenfalls gebaut

## Ausgaben

- Preflight Report:
  - `01_CORE\guardian\logs\preflight_report.json`
- Guardian Audit Log:
  - `01_CORE\guardian\logs\guardian.log`
- Violations:
  - `01_CORE\guardian\violations.json`
- Evidence Packs:
  - `04_OUTPUT\evidence_packs\GUARDIAN\<timestamp>_<decision>_<reason>\`
