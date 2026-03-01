# PHASE6_OPERATOR_ESCALATION_INCIDENT_RUNBOOK_DE.md

Status: Active  
Datum: 2026-03-01  
Scope: Phase-6 P6-07

## Ziel

- Eskalations- und Incident-Kommunikation auf Phase-6-Stand operationalisieren.
- Einheitliche Operator-Abläufe fuer Severity-Einstufung, Kommunikationskadenz und Evidence-Sicherung.

## Severity-Modell (Phase 6)

- `SEV1`: Kritischer Ausfall mit breitflaechigem Impact, sofortige Eskalation an Incident Commander und Leadership.
- `SEV2`: Hoher Impact mit degradiertem Betrieb, Eskalation an Ops + Produkt-/Stakeholder-Owner.
- `SEV3`: Begrenzter Impact, Teaminterne Behandlung mit geplanten Updates.
- `SEV4`: Minor Incident/Anomalie, Standard-Backlog + Monitoring.

## Eskalationsmatrix

1. Incident erkennen und klassifizieren
- `pwsh ./vo3lkr.ps1 doctor`
- `pwsh ./vo3lkr.ps1 verify -Smoke -SkipStatepack`
- Severity (`SEV1..SEV4`) innerhalb von 10 Minuten festlegen.

2. Rollen aktivieren
- Incident Commander (IC)
- Comms Owner
- Technical Lead
- Recorder (Evidence/Timeline)

3. Kommunikationskanal starten
- Primär: `ops-bridge`
- Bei `SEV1`/`SEV2`: zusätzlich `leadership-updates`

## Kommunikationskadenz

- `SEV1`: Erstmeldung <= 10 Minuten, danach alle 15 Minuten.
- `SEV2`: Erstmeldung <= 15 Minuten, danach alle 30 Minuten.
- `SEV3`: Erstmeldung <= 30 Minuten, danach stündlich.
- `SEV4`: Dokumentation im Tagesreport ausreichend.

## Standardisierte Comms-Pakete

- Tool: `tools/phase6_incident_comms_pack.py`
- Zweck: Konsistente Initial-/Recovery-/Closure-Messages in JSON + Markdown.

```powershell
python tools/phase6_incident_comms_pack.py `
  --incident-id INC-2026-03-01-P6-07 `
  --severity SEV2 `
  --summary "Phase-6 operator escalation communication dry-run" `
  --impact "No production impact (acceptance drill)" `
  --eta-minutes 30 `
  --channels "ops-bridge,leadership-updates" `
  --out-json docs/runbooks/PHASE6_INCIDENT_COMMS_PACK_2026-03-01.json `
  --out-md reports/phase6/incident_comms_pack_latest.md
```

## Evidence-Pflicht

- `output/DOCTOR_SUMMARY.json`
- `output/VERIFY_SUMMARY.json` (falls Verify gelaufen)
- `docs/runbooks/PHASE6_INCIDENT_COMMS_PACK_2026-03-01.json`
- Incident-Timeline (Start, Updates, Recovery, Closure)
- Ledger-Referenz fuer relevante Governance-Entscheidung

## Weekly Drill

- Workflow: `.github/workflows/phase6-incident-comms-drill-weekly.yml`
- Ziel: Wiederholbare Kommunikationsuebung mit versionierten Artefakten.

## Abgrenzung / Referenzen

- Recovery/Rollback-Grundablauf bleibt in:
  - `docs/runbooks/INCIDENT_RECOVERY_ROLLBACK_RUNBOOK_DE.md`
- Phase-6 spezifische Governance-Signale:
  - `docs/runbooks/PHASE6_GOVERNANCE_DASHBOARD_SNAPSHOT_2026-03-01.json`
