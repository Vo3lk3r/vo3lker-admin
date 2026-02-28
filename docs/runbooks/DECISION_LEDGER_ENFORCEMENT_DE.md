# Decision Ledger Enforcement (DE)

## Single Source of Truth
- Allowlist/Denylist + Enforcement laufen zentral ueber:
  - `tools/gitguardian_autopilot/config.yml`
  - `tools/gitguardian_autopilot/guardian.py`

## Allowlist Patch (intern, kein Public-Publish)
Folgende Pfade sind jetzt als interne Governance-Artefakte erlaubt:
- `governance/decisions.jsonl`
- `governance/decisions_schema.json`
- `tools/decision_*.py` (abgedeckt durch `tools/`)
- `docs/decision_*` (abgedeckt durch `docs/`)
- `codex/*ledger*` (abgedeckt durch `codex/`)

Wichtig:
- `public_use` bleibt weiterhin implizit DENY.
- Die Aenderung reduziert nur `outside_allowlist`-Rauschen, sie lockert keine Publish-Safety.

## C-Enforcement (harte Sperre)
Wenn eine C-Klasse-Aktion erkannt wird (money/legal/public/data/secrets/irreversible), dann gilt:
1. Vor Ausfuehrung muss ein frischer Eintrag in `governance/decisions.jsonl` existieren.
2. Pflichtfelder: `decision`, `risk_level`, `timestamp`, `actor`.
3. Ohne passenden Eintrag:
   - Ausfuehrung wird blockiert
   - Decision Card wird erstellt (`docs/runbooks/decision_cards/*.md`)
   - Incident wird angehaengt (`logs/gitguardian_autopilot/incidents.jsonl`)

## Logging-Befehl (einfach)
```powershell
python tools/decision_log_append.py --decision "..." --risk_level "MED" --reason "..." --evidence "pfad1,pfad2"
```

Keine Secrets oder personenbezogenen Daten in den Ledger schreiben.

## Validierung
Ausgefuehrte Kommandos:
```powershell
python -m compileall tools/gitguardian_autopilot -q
pytest -q tests/tools/test_gitguardian_autopilot_smoke.py
.venv\Scripts\python.exe tools\gitguardian_autopilot\guardian.py status
.venv\Scripts\python.exe tools\gitguardian_autopilot\guardian.py scan
.venv\Scripts\python.exe tools\gitguardian_autopilot\guardian.py plan
.venv\Scripts\python.exe tools\gitguardian_autopilot\guardian.py run-once
```

Ergebnisse:
- `compileall`: OK
- `pytest`: 15 passed
- `run-once`: `nichts_zu_tun`, Risiko `LOW`

Before/After-Nachweis fuer Allowlist-Rauschen (Simulation auf gleicher Datei):
- Before:
  - `outside_allowlist=['governance/decisions.jsonl']`
  - Risiko: `MEDIUM`
- After:
  - `outside_allowlist=[]`
  - Risiko: `LOW`

C-Enforcement-Nachweis (Simulation ohne Ledger):
- Ergebnis: `blocked=True`
- Decision Card erzeugt unter `docs/runbooks/decision_cards/...`

## Was passiert ohne menschliches Logging?
- C-Klasse-Aktionen werden nicht ausgefuehrt.
- System erzeugt Decision Card + Incident.
- Erst nach Ledger-Log kann der Lauf weitergehen.
