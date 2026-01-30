# VO3LK3R Patchset: Co-Worker Produkt-Pipeline + Einnahme-Forecast (v1.1)
**Datum:** 2026-01-28

## Zweck
Dieses Patchset ergänzt dein bestehendes Vo3lk3r-System um:
- Produkt-Pipeline (Stages + Regeln)
- Scoring/Ampel (einheitlich, auditfähig)
- Einnahme-Forecast (standardisiertes Modell)
- Templates (Decision Sheet, Product Brief, Weekly Summary)
- Runner-Script (lokal, ohne externe Dienste)
- SSOT-Register (CSV) + JSON-Schemas
- Install-Scripts (PowerShell + Bash)
- Beispiel-Daten + Checklists

## Sicherheitsprinzip
- Keine Veröffentlichung/Posts/Livegänge
- Keine finalen Entscheidungen
- Eskalation bei Recht/Geld/Außenwirkung

## Schnellstart (Windows PowerShell)
```powershell
pwsh -File .\install\install.ps1 -Target "C:\Users\volke\Vo3lk3r"
```

## Schnellstart (Linux/macOS Bash)
```bash
bash ./install/install.sh "$HOME/Vo3lk3r"
```

## Ordnerziel
Standard ist:
`<TARGET>\01_SYSTEM\CO_WORKER\`

Du kannst den Target-Pfad frei wählen.

## Neu in v1.2: Auto-Generator
Der Auto-Generator liest eine erweiterte SSOT-Datei:
`01_SYSTEM/CO_WORKER/05_SSOT/ideas_queue.csv`

und erstellt in `01_SYSTEM/CO_WORKER/99_OUT/`:
- `candidates/<idea_id>/decision.json`
- `candidates/<idea_id>/decision.md`
- `weekly_report.md`
- `products_register_proposed.csv`
- `decisions_register_proposed.csv`

### Start (PowerShell)
```powershell
$CW="C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER"
python "$CW\08_RUNNER\autogen_reports.py" --ideas "$CW\05_SSOT\ideas_queue.csv" --outdir "$CW\99_OUT" --week "KW-{{KW}}"
```
