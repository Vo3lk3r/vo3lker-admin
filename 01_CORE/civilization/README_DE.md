# VO3LK3R Civilization Engine (DE)

Die Civilization Engine erweitert das bestehende VO3LK3R AI OS um eine digitale Organisationsschicht mit Rollen, Governance, Workflows, Tickets und Auditierbarkeit.

## Kernfunktionen
- Organisationsmodell (`org_model.json`) mit Abteilungen, KPI und Eskalationsregeln.
- Rollenbasiertes Zugriffssystem (RBAC) mit Risikoobergrenzen.
- Workflow-Engine mit Zustandsmodell:
  `draft -> queued -> running -> blocked -> done -> failed -> postmortem`
- Ticket-System mit Queue-Integration.
- Policy-as-Code Enforcement (Sandbox, Destruktiv-Token, Network-off, Action-Allowlist).
- Audit-Log als JSONL plus menschenlesbare Logs.
- Evidence-Pack Builder mit Log-/Policy-/Manifest-/Hash-Buendelung.
- Arbitration, KPI-Scoreboard, Hiring-Requests, Training-Playbooks, Simulation.

## Verzeichnis
- `01_CORE/civilization/org`
- `01_CORE/civilization/roles`
- `01_CORE/civilization/workflows`
- `01_CORE/civilization/tickets`
- `01_CORE/civilization/governance`
- `01_CORE/civilization/audits`
- `01_CORE/civilization/arbitration`
- `01_CORE/civilization/incentives`
- `01_CORE/civilization/hiring`
- `01_CORE/civilization/training`
- `01_CORE/civilization/simulation`
- `01_CORE/civilization/scripts`

## Start / Stop / Healthcheck
Aus Repo-Root ausfuehren:

```powershell
pwsh -File .\01_CORE\civilization\scripts\start_civ_engine.ps1
pwsh -File .\01_CORE\civilization\scripts\healthcheck_civ_engine.ps1
pwsh -File .\01_CORE\civilization\scripts\stop_civ_engine.ps1
```

API optional starten:

```powershell
pwsh -File .\01_CORE\civilization\scripts\start_civ_engine.ps1 -WithApi -Port 8787
```

## Demo-Validierung (Pflichtablauf)
1. Demo-Ticket erstellen, Simulation, Real-Run (nicht destruktiv):
```powershell
$env:PYTHONPATH = "$PWD\01_CORE;$env:PYTHONPATH"
python .\01_CORE\civilization\workflows\workflow_engine.py --bootstrap
python .\01_CORE\civilization\workflows\workflow_engine.py --demo
```

2. Erwartete Ergebnisse:
- `simulation.state` ist `done` oder `blocked` mit dokumentiertem Grund.
- `real.state` ist `done` bei nicht-destruktivem Ablauf.
- Evidence Pack liegt unter `04_OUTPUT\evidence_packs\<ticket_id>\`.

3. Einzelworkflow dry-run:
```powershell
$env:PYTHONPATH = "$PWD\01_CORE;$env:PYTHONPATH"
python .\01_CORE\civilization\workflows\workflow_engine.py --run compliance_loop --simulate
```

## API-Endpunkte
Erweitert im Control Center:
- `GET /api/civ/org`
- `GET /api/civ/roles`
- `GET /api/civ/workflows`
- `GET /api/civ/tickets`
- `GET /api/civ/violations`
- `GET /api/civ/scoreboard`
- `POST /api/civ/tickets/create`
- `POST /api/civ/workflows/run`

Alle Endpunkte liefern JSON.

## Sicherheitsregeln
- Sandbox strikt auf `C:\Users\volke\Vo3lk3r`.
- Netzwerk standardmaessig aus.
- Destruktive Schritte nur mit `APPROVE_DESTRUCTIVE_STEP`.
- Secrets nie im Klartext ausgeben.
- Jeder Schritt erzeugt Audit-Eintrag und Log-Zeile.
