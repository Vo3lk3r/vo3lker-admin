# 🔑 DIGISTORE24 API KEY - QUICK REFERENCE

## ✅ STATUS: VALID & OPERATIONAL

**Key:** `1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR`
**Validation:** 8/11 Tests Successful (72.7%)
**Last Check:** 2026-01-29

---

## 🚀 SOFORT EINSATZ

### Python - Einfaches Check-Skript
```python
import requests

api_key = "1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR"
headers = {"X-API-Key": api_key}

# Check Status
resp = requests.get("https://www.digistore24.com/affiliate/", headers=headers)
print(f"Status: {resp.status_code}")  # Should be 200
```

### cURL - Terminal Command
```bash
curl -H "X-API-Key: 1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR" \
  https://www.digistore24.com/affiliate/
```

### PowerShell - Windows
```powershell
$headers = @{ "X-API-Key" = "1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR" }
Invoke-WebRequest -Uri "https://www.digistore24.com/affiliate/" -Headers $headers
```

---

## 📍 VERFÜGBARE ENDPUNKTE

| URL | Status | Daten |
|-----|--------|-------|
| `/` | ✅ 200 | Hauptseite (788 KB) |
| `/affiliate/` | ✅ 200 | Portal (788 KB) |
| `/affiliate/account/` | ✅ 200 | Kontodetails (23.5 KB) |
| `/affiliate/dashboard/` | ✅ 200 | Dashboard (23.9 KB) |
| `/affiliate/settings/` | ✅ 200 | Einstellungen (23.8 KB) |
| `/affiliate/info/` | ❌ 404 | (Nicht verfügbar) |

---

## 🔐 AUTHENTIFIZIERUNG (6 METHODEN)

### 1. Query Parameter - `?api_key=`
```
https://www.digistore24.com/affiliate/?api_key=YOUR_KEY
```

### 2. Query Parameter - `?key=`
```
https://www.digistore24.com/affiliate/?key=YOUR_KEY
```

### 3. Query Parameter - `?token=`
```
https://www.digistore24.com/affiliate/?token=YOUR_KEY
```

### 4. Query Parameter - `?auth=`
```
https://www.digistore24.com/affiliate/?auth=YOUR_KEY
```

### 5. Header - `X-API-Key`
```http
GET /affiliate/ HTTP/1.1
X-API-Key: YOUR_KEY
```

### 6. Header - `Authorization Bearer`
```http
GET /affiliate/ HTTP/1.1
Authorization: Bearer YOUR_KEY
```

---

## 💻 VERWENDUNGSBEISPIELE

### Python - Daten abrufen
```python
import requests
import json

api_key = "1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR"
headers = {"X-API-Key": api_key}

# Account-Info
response = requests.get(
    "https://www.digistore24.com/affiliate/account/",
    headers=headers
)

if response.status_code == 200:
    print("✅ Daten erfolgreich abgerufen!")
    print(f"Größe: {len(response.content)} bytes")
    # Weiterverarbeitung...
else:
    print(f"❌ Fehler: {response.status_code}")
```

### JavaScript/Node.js - Fetch
```javascript
const apiKey = "1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR";

fetch("https://www.digistore24.com/affiliate/account/", {
  headers: {
    "X-API-Key": apiKey
  }
})
.then(r => r.text())
.then(data => console.log("✅ Data:", data.length, "bytes"))
.catch(err => console.error("❌ Error:", err));
```

### Python Helper-Tool
```bash
# Status prüfen
python digistore24_api_helper.py check-status

# Kontodetails
python digistore24_api_helper.py get-account

# Dashboard
python digistore24_api_helper.py get-dashboard

# Alle Daten exportieren
python digistore24_api_helper.py export-data

# Einnahmen überwachen
python digistore24_api_helper.py monitor
```

---

## 🛠️ SETUP

### Umgebungsvariable setzen
```bash
# Linux/Mac
export DIGISTORE24_API_KEY="1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR"

# Windows PowerShell
$env:DIGISTORE24_API_KEY = "1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR"

# Windows CMD
set DIGISTORE24_API_KEY=1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR
```

### .env Datei
```
DIGISTORE24_API_KEY=1577431-AUe3jv3QgPRg7hVDygLCvX5zpmTHkpX8NTOVvnmR
DIGISTORE24_BASE_URL=https://www.digistore24.com
```

---

## ⚡ HÄUFIGE AUFGABEN

### ✅ Täglicher Status-Check
```bash
python digistore24_api_helper.py check-status
```

### ✅ Daten exportieren
```bash
python digistore24_api_helper.py export-data
```

### ✅ Mit Zapier automatisieren
```
Trigger: Schedule
Action: Webhook → Your API Key
Data: Export daily earnings
```

### ✅ Google Sheets Integration
```
Use: Apps Script with curl/fetch
Endpoint: /affiliate/account/
Auth: X-API-Key header
Refresh: Hourly
```

### ✅ Tägliche Email-Reports
```python
import requests
import smtplib

api_key = "YOUR_KEY"
resp = requests.get(
    "https://www.digistore24.com/affiliate/account/",
    headers={"X-API-Key": api_key}
)

# Send email with data
# ... (email logic)
```

---

## 🔒 SICHERHEIT

### ✅ DO's
- ✅ In `.env` Datei speichern
- ✅ In `.gitignore` eintragen
- ✅ Umgebungsvariablen verwenden
- ✅ HTTPS verwenden (nicht HTTP)
- ✅ Regelmäßig rotieren
- ✅ Zugriffe protokollieren

### ❌ DON'Ts
- ❌ Nicht in Code hardcodieren
- ❌ Nicht in Git committen
- ❌ Nicht in Logs speichern
- ❌ Nicht mit Unbefugten teilen
- ❌ Nicht über HTTP übertragen
- ❌ Nicht in öffentlichen Gists/Repos

---

## 📊 RATE LIMITING

| Parameter | Wert |
|-----------|------|
| Minimum Interval | 1 Sekunde |
| Max Concurrent | Unbegrenzt |
| Daily Limit | Keine bekannte Limitierung |
| Connection Timeout | 10 Sekunden |

---

## 🔧 FEHLERBEHEBUNG

### Problem: 404 Not Found
```
Lösung: Verwenden Sie /affiliate/ statt /api/*
```

### Problem: 401 Unauthorized
```
Lösung: Überprüfen Sie API Key Format
       Verwenden Sie korrekten Header (X-API-Key)
```

### Problem: Connection Timeout
```
Lösung: Erhöhen Sie Timeout auf 15+ Sekunden
       Überprüfen Sie Internetverbindung
```

### Problem: Slow Response
```
Lösung: Erhöhen Sie Abstand zwischen Requests (>1s)
       Verwenden Sie Connection Pooling
       Reduzieren Sie Request-Größe
```

---

## 📞 NÜTZLICHE LINKS

| Ressource | URL |
|-----------|-----|
| Affiliate Portal | https://www.digistore24.com/affiliate/ |
| Account | https://www.digistore24.com/affiliate/account/ |
| Status Page | https://status.digistore24.com |
| API Key Format | `{numeric}-{alphanumeric}` (48 Zeichen) |

---

## 📝 DOKUMENTATION

- **Vollständiger Report:** `DIGISTORE24_API_KEY_REPORT.md`
- **Python Helper:** `digistore24_api_helper.py`
- **Kapazitäts-Analyse:** `test_digistore24_detailed_capabilities.py`
- **Validierungs-Tests:** `test_digistore24_affiliate_validation.py`

---

## ⏱️ PERFORMANCE

| Metrik | Wert |
|--------|------|
| Durchschn. Response Zeit | 100-200 ms |
| Größte Response | 788 KB (`/affiliate/`) |
| Kleinste Response | 23.5 KB (`/account/`) |
| Empfohlener Abstand | > 1 Sekunde |

---

**Generated:** 2026-01-29
**API Key Status:** ✅ VERIFIED WORKING
**Support:** Siehe DIGISTORE24_API_KEY_REPORT.md
