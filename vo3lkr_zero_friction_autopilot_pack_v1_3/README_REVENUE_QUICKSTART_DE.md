# Revenue SAFE MODE – Quickstart (DE)

## Ziel
Schneller Start für den täglichen SAFE-MODE Lauf ohne Veröffentlichung.

## 1) Kompletten Tageslauf starten
```powershell
pwsh -File .\tools\revenue_all_in_one.ps1 -NoMirror
```

## 2) Nur Kernlauf (ohne Bundle)
```powershell
pwsh -File .\tools\revenue_manual_fallback.ps1 -NoMirror
```

## 3) Systemstatus prüfen (1 Datei)
```powershell
pwsh -File .\tools\revenue_system_status.ps1
```

## 4) Go/No-Go neu berechnen
```powershell
pwsh -File .\tools\revenue_review_apply.ps1
```

## 5) Panikknopf aktivieren
```powershell
New-Item -ItemType File -Path .\REVENUE_OFF -Force
```
Stop aufheben:
```powershell
Remove-Item .\REVENUE_OFF -Force
```

## Erwartete Kerndateien
- `reports/revenue_engine/YYYY-MM-DD__system_status_de.md`
- `reports/revenue_engine/YYYY-MM-DD__morning_brief_de.md`
- `reports/revenue_engine/YYYY-MM-DD__evening_wrap_de.md`
- `reports/revenue_engine/YYYY-MM-DD__handover_de.md`

## Safety
- Kein Publish ohne explizite Freigabe.
- Keine finanziellen Aktionen.
- Standardentscheidung bleibt NO-GO, bis alle Gates erfüllt sind.
