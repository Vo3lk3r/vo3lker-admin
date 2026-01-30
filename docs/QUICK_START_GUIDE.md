# 🚀 QUICK-START GUIDE

**Schnelleinstieg für die nächsten Schritte**

---

## 5-Minute Quick Start

### 1️⃣ Öffne die Dokumentation
```powershell
# Öffne eine dieser Dateien im Editor:
code C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\COMPLETE_SETUP_GUIDE.md
code C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\SYSTEM_STATUS_OVERVIEW.md
code C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\COWORKER_ORDNER_SCAN_REPORT.md
```

### 2️⃣ Review Auto-Generated Decisions
```powershell
# Öffne Decision-Markdown:
notepad "C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\99_OUT\candidates\AI-COPY-001\decision.md"

# Oder als JSON:
notepad "C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\99_OUT\candidates\AI-COPY-001\decision.json"
```

### 3️⃣ Review Weekly Report
```powershell
# Öffne Weekly Summary:
notepad "C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\99_OUT\weekly_report.md"
```

### 4️⃣ Teste Auto-Generator mit deinen Daten
```powershell
# Schritt A: Öffne ideas_queue.csv:
notepad "C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\05_SSOT\ideas_queue.csv"

# Schritt B: Füge neue Zeile hinzu (Kopiere Format von bestehenden):
# id,title,desc,category,stage,status,owner,price,refund,conversion,...

# Schritt C: Speichern & Ausführen:
cd C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER
python 08_RUNNER\autogen_reports.py --ideas 05_SSOT\ideas_queue.csv --outdir 99_OUT --week "KW-06"

# Schritt D: Neue Decisions ansehen:
# 99_OUT/candidates/<deine_id>/decision.md
```

---

## Häufige Befehle

### Auto-Generator ausführen
```powershell
cd C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER

# Mit Defaults
python 08_RUNNER\autogen_reports.py --ideas 05_SSOT\ideas_queue.csv --outdir 99_OUT

# Mit Custom Woche
python 08_RUNNER\autogen_reports.py --ideas 05_SSOT\ideas_queue.csv --outdir 99_OUT --week "KW-06"
```

### Digistore24 Integration ausführen
```powershell
cd C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER

# Sync mit Digistore24 & erstelle Beispiel
python 08_RUNNER\digistore24_integration.py

# Mit Custom API Key
$env:DIGISTORE24_API_KEY="dein-key-hier"
python 08_RUNNER\digistore24_integration.py
```

### Dateien ansehen
```powershell
# Master-Register
cat C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\05_SSOT\products_register.csv
cat C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\05_SSOT\decisions_register.csv
cat C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\05_SSOT\ideas_queue.csv

# Aktuelle Decisions
dir C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\99_OUT\candidates\

# Weekly Report
cat C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\99_OUT\weekly_report.md
```

---

## CSV-Format Referenz

### ideas_queue.csv
```csv
idea_id,title,description,category,stage,status,owner,price_eur,refund_rate,conversion_rate,traffic_monthly,platform_fee_percent,cashflow,hours,complexity,scalability,reusability,risk,risk_level,notes,format,created_at

# Beispiel:
AI-COPY-001,AI-Copywriting,KI für Texte,Software,prototype,new,volke,49,0.05,0.03,5000,0.15,15000,40,3,4,4,3,2,MVP,digital_product,2026-01-28T22:38:00Z
```

### products_register.csv
```csv
product_id,name,category,status,owner,created_at,forecast_3m,forecast_6m,forecast_12m

# Beispiel:
P001,AI Copywriter,Software,go,volke,2026-01-28T22:39:00Z,3750,7500,15000
```

### decisions_register.csv
```csv
decision_id,idea_id,status,score,forecast_3m,approved_by,approved_at

# Beispiel:
D_AI-COPY-001,AI-COPY-001,go,75,3750,system,2026-01-28T22:39:00Z
```

---

## Fehlerbehandlung

### Fehler: "Python nicht gefunden"
```powershell
# Nutze expliziten Pfad zur venv:
& "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\.venv\Scripts\python.exe" script.py
```

### Fehler: "CSV hat falsche Spalten"
```powershell
# Stelle sicher, dass alle erforderlichen Spalten existieren:
# Required: idea_id, title, description, category, stage, status, owner, price_eur,
#           refund_rate, conversion_rate, traffic_monthly, platform_fee_percent,
#           cashflow, hours, complexity, scalability, reusability, risk, risk_level,
#           notes, format, created_at

# Einfachstes: Kopiere Format von bestehender Zeile
```

### Fehler: "Datei nicht gefunden"
```powershell
# Stelle sicher, dass CoWorker installiert ist:
Test-Path "C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER"

# Wenn False, installiere neu:
# Folge den Schritten in COMPLETE_SETUP_GUIDE.md
```

### Fehler: "Digistore24 API Key ungültig"
```powershell
# Prüfe API Key in .env Datei:
cat C:\Users\volke\.env.digistore24

# Key sollte sein: 1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR
```

---

## Automatisierung (Optional)

### Täglicher Auto-Sync (PowerShell Scheduled Task)
```powershell
# Erstelle Task für täglichen Sync um 08:00 Uhr
$trigger = New-ScheduledTaskTrigger -Daily -At 08:00AM
$action = New-ScheduledTaskAction `
  -Execute "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\.venv\Scripts\python.exe" `
  -Argument "C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\08_RUNNER\digistore24_integration.py"

Register-ScheduledTask -TaskName "CoWorker Daily Sync" -Trigger $trigger -Action $action -Force
```

### Wöchentliche Reports (PowerShell Scheduled Task)
```powershell
# Erstelle Task für wöchentliche Reports um Montag 09:00
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 09:00AM
$action = New-ScheduledTaskAction `
  -Execute "C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\.venv\Scripts\python.exe" `
  -Argument "C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\08_RUNNER\autogen_reports.py --ideas 05_SSOT\ideas_queue.csv --outdir 99_OUT"

Register-ScheduledTask -TaskName "CoWorker Weekly Reports" -Trigger $trigger -Action $action -Force
```

---

## Checklisten

### Täglich
- [ ] 99_OUT/ auf neue Decisions prüfen
- [ ] Offene Go-Entscheidungen reviewen
- [ ] Conditional-Kandidaten mit Team diskutieren

### Wöchentlich
- [ ] Weekly Report lesen
- [ ] KPI-Dashboard aktualisieren
- [ ] Neue Ideen sammeln & hinzufügen
- [ ] Auto-Generator mit neuen Daten ausführen
- [ ] Forecast-Accuracy überprüfen

### Monatlich
- [ ] Launch-Status für Go-Produkte prüfen
- [ ] Performance von Live-Produkten analysieren
- [ ] Forecast-Model anpassen
- [ ] Team-Training durchführen

---

## Integration mit anderen Tools

### Mit Excel (wenn gewünscht)
```powershell
# Exportiere CSV als Excel
$csv = "C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\05_SSOT\decisions_register.csv"
$xlsx = $csv -replace '.csv', '.xlsx'

# Mit PowerShell/Excel API
$xl = New-Object -ComObject Excel.Application
$wb = $xl.Workbooks.Open($csv)
$wb.SaveAs($xlsx, 51)  # 51 = Excel Format
$xl.Quit()
```

### Mit Slack (Notifications)
```python
# In autogen_reports.py (nicht im Scope, aber möglich):
import requests
webhook = "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
message = {"text": f"✅ {len(decisions)} Decisions generiert - {go_count} Go!"}
requests.post(webhook, json=message)
```

### Mit Git (Version Control)
```powershell
# Kommitiere Änderungen:
cd C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check
git add 05_SSOT/
git add 99_OUT/
git commit -m "Auto-generated decisions KW-05: 2 Go products"
git push
```

---

## Support & Debugging

### Logs anzeigen
```powershell
# Letzte 50 Zeilen von stdout
python autogen_reports.py 2>&1 | tail -50
```

### System-Info
```powershell
# Zeige Python Version
python --version

# Zeige installierte Packages
pip list | grep -E 'requests|beautifulsoup'

# Zeige Disk Usage
dir C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER | Get-ChildItem -Recurse | Measure-Object -Property Length -Sum
```

### API-Test
```powershell
# Teste Digistore24 Connection
python digistore24_api_helper.py

# Oder direkt:
$api_key = "1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR"
$url = "https://www.digistore24.com/api/affiliate/products?affiliate=1577431&key=$api_key&json=true"
Invoke-RestMethod -Uri $url
```

---

## Links & Referenzen

### Dokumentation
- [COMPLETE_SETUP_GUIDE.md](COMPLETE_SETUP_GUIDE.md) - Detaillierte Integration
- [SYSTEM_STATUS_OVERVIEW.md](SYSTEM_STATUS_OVERVIEW.md) - Status Dashboard
- [COWORKER_ORDNER_SCAN_REPORT.md](COWORKER_ORDNER_SCAN_REPORT.md) - System-Details

### Verzeichnisse
- **CoWorker Root:** `C:\Users\volke\Vo3lk3r\01_SYSTEM\CO_WORKER\`
- **SSOT Registers:** `05_SSOT/`
- **Scripts:** `08_RUNNER/`
- **Output:** `99_OUT/`

### APIs
- **Digistore24:** https://www.digistore24.com/
- **API Docs:** (Verfügbar nach Auth)

---

**Fragen?** Schau in COMPLETE_SETUP_GUIDE.md oder SYSTEM_STATUS_OVERVIEW.md! 📚

Viel Erfolg beim Produkt-Management! 🚀
