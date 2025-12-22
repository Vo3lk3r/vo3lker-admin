# Vo3lk3r VS Code One-Click PDF Pack

Ziel: **1 Klick = neues PDF** im Ordner `out/`.

Hinweis: `out/` (sowie `output/` und `exports/`) sind **Runtime-Ordner**, werden **nicht** versioniert (gitignored) und bei Checks/Workflows automatisch angelegt.

## Install
1) Entpacke `.vscode` in deinen Projekt-Root (da wo `requirements.txt` liegt).
2) Öffne VS Code mit **File > Open Folder** -> Projekt-Root.

## One-Click
### Option A (echter 1-Klick-Workflow)
- Links auf **Run & Debug** (Play-Icon)
- Oben Konfiguration: **PDF: Generate (Python make_pdf.py)**
- **Grünen Play-Button** klicken
-> Beim nächsten Mal ist es wirklich nur noch: **Play**.

### Option B (Build Task)
- Menü **Terminal > Run Build Task**
oder Tastatur: **Ctrl+Shift+B**
-> Task ist auf **PDF: Generate (make_pdf.py)** gesetzt.

## Falls requirements fehlen
- `Terminal > Run Task` -> **PDF: Install requirements.txt**

## Production Cutover v1 (3 Befehle)
1) Doctor: `pwsh -File vo3lkr.ps1 doctor`
2) Config + Inbox: `Copy-Item 01_SYSTEM/base/CONNECTOR_CONFIG.template.json 01_SYSTEM/base/CONNECTOR_CONFIG.json -Force` (danach echte Inbox-Dateien nach `data/inbox/telegram_export/` oder `data/inbox/eml/` legen)
3) Autopilot: `pwsh -File vo3lkr.ps1 autopilot -Verify -Smoke -CI -Limit 1`
4) Nächster Content-Build (Queue): `pwsh -File vo3lkr.ps1 autopilot -Content -Verify:$false -Ingest:$false -Limit 1`

## Live Inbox Run (real Inputs, ohne Fummelei)
1) Doctor & Folders: `pwsh -File vo3lkr.ps1 doctor`
2) Config + Drop: `Copy-Item 01_SYSTEM/base/CONNECTOR_CONFIG.template.json 01_SYSTEM/base/CONNECTOR_CONFIG.json -Force; mkdir data/inbox/telegram_export -Force; mkdir data/inbox/eml -Force;` dann `export.json` bzw. `.eml` dort ablegen
3) Run & Build: `pwsh -File vo3lkr.ps1 autopilot -Verify -Smoke -CI -Limit 1`

## Weekly KPI Report
- Generiere KPI-Übersicht aus Autopilot-Runs: `pwsh -File tools/generate_weekly_kpi.ps1`
- Output: `output/autopilot_scheduled/WEEKLY_KPI.html`
- Datenbasis: `01_SYSTEM/registers/autopilot_runs.csv` (wird pro Autopilot-Run automatisch fortgeschrieben)
