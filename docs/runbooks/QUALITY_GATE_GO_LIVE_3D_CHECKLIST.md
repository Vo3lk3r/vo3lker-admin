# Quality Gate Go-Live (3 Tage)

Zeitraum: `YYYY-MM-DD` bis `YYYY-MM-DD`  
Scope: `main/master` Branch Protection + Unified Quality Gate

## Rollen
- Release Owner: `<name>`
- Platform Owner: `<name>`
- QA Owner: `<name>`
- Security Owner: `<name>`
- Compliance Owner: `<name>`

## Day 1 - Baseline Required

### Aufgaben
- [ ] Branch Protection auf Profil `baseline` ausrichten.
- [ ] Required Checks setzen:
  - [ ] `Quality Gate Unified`
  - [ ] `Decision Ledger Guard`
  - [ ] `Docs Drift Check`
  - [ ] `Gate Matrix Validate`
- [ ] Workflow-Run mit `profile=baseline`, `strict=false` durchführen.
- [ ] 3 Test-PRs validieren (code-only, risk-change, docs-change).

### Abnahme
- [ ] Keine fehlenden Required Checks.
- [ ] Keine unerwarteten Merge-Blocker.
- [ ] Audit-Report grün (`Branch Protection Policy Audit`).

## Day 2 - Hardened Soft

### Aufgaben
- [ ] `Quality Gate Unified` auf `profile=hardened`, `strict=false`.
- [ ] Warn-Fails erfassen und zuweisen (Owner + ETA).
- [ ] Regelwerk bei Noise kalibrieren:
  - [ ] `docs_drift_map.json`
  - [ ] `test_impact.py`
  - [ ] `check_rollout.json`
- [ ] Daily Review (max 20 Min): Top 5 Warn-Fails.

### Abnahme
- [ ] Warn-Fails sind nachvollziehbar und priorisiert.
- [ ] Keine kritischen False Positives ohne Owner.
- [ ] KPI- und Governance-Reports werden erzeugt.

## Day 3 - Hardened Strict

### Aufgaben
- [ ] `Quality Gate Unified` auf `profile=hardened`, `strict=true`.
- [ ] Branch Protection auf hardened required checks finalisieren:
  - [ ] `Quality Gate Unified`
  - [ ] `Decision Ledger Guard`
  - [ ] `Docs Drift Check`
  - [ ] `Gate Matrix Validate`
  - [ ] `KPI Data Contract`
  - [ ] `Security Smoke`
  - [ ] `Test Impact`
- [ ] Go-Live-Abnahme durchführen.

### Abnahme
- [ ] Hardened-Policy Audit grün.
- [ ] Neue PRs laufen stabil durch den Gate-Flow.
- [ ] Open Critical Security Findings = `0`.
- [ ] Red KPI Blocker = `0` oder explizit genehmigte Ausnahme.

## Go/No-Go

### Go
- [ ] Fehlalarmrate niedrig und beherrschbar.
- [ ] Keine offenen kritischen Blocker.
- [ ] Owner/Oncall für Incident-Eskalation bestätigt.

### No-Go
- [ ] >10% PRs scheitern wegen Fehlkonfiguration.
- [ ] Wiederholte Blocker ohne kurzfristige Mitigation.

## Rollback (Sofortplan)
- [ ] Profil zurück auf `baseline`.
- [ ] `strict=false`.
- [ ] Hard-Fail-Regeln auf Warn-Level zurücksetzen.
- [ ] Incident/Root-Cause dokumentieren + Re-Entry-Termin festlegen.

## Nach-Go-Live (48h)
- [ ] KPI-Vergleich vor/nach Go-Live dokumentieren.
- [ ] Top 3 Reibungspunkte mit Fix-Termin erfassen.
- [ ] Nächste Optimierungsrunde planen (Woche +1).
