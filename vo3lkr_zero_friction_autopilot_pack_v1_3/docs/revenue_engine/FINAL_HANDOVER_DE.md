# Final Handover – Revenue SAFE MODE (DE)
Stand: 2026-02-23

## Zielstatus
Lokaler Revenue-Vorbereitungsmodus ist produktiv nutzbar, mit klaren Sicherheitsgrenzen:
- kein Publish ohne explizite Freigabe
- keine finanziellen Aktionen
- vollständige Tages-/Wochen-/Monats-Transparenz

## Kernmodule (Tools)
- `tools/revenue_safe_run_once.ps1`
- `tools/revenue_manual_fallback.ps1`
- `tools/revenue_all_in_one.ps1`
- `tools/revenue_daily_bundle.ps1`
- `tools/revenue_system_status.ps1`
- `tools/revenue_doctor.ps1`
- `tools/revenue_gate_check.ps1`
- `tools/revenue_review_apply.ps1`
- `tools/revenue_weekly_review.ps1`
- `tools/revenue_monthly_rollup.ps1`
- `tools/revenue_morning_brief.ps1`
- `tools/revenue_evening_wrap.ps1`
- `tools/revenue_topic_to_script.py`

## Dokumentation
- `README_REVENUE_QUICKSTART_DE.md`
- `docs/revenue_engine/OPERATIONS_RUNBOOK_DE.md`
- `docs/revenue_engine/GO_NO_GO_UPLOAD_DE.md`
- `docs/revenue_engine/REVIEW_CHECKLIST_DE.md`
- `docs/revenue_engine/DIGISTORE24_DUE_DILIGENCE_DE.md`

## Standardbetrieb
Empfohlen (kompletter Lauf):
```powershell
pwsh -File .\tools\revenue_all_in_one.ps1 -NoMirror
```

Alternative Kernlauf:
```powershell
pwsh -File .\tools\revenue_manual_fallback.ps1 -NoMirror
```

## Ausgaben
Lokal unter:
- `reports/revenue_engine/`
- `reports/revenue_engine/history/`
- `reports/revenue_engine/mirror/` (Mirror-Fallback)

Typische Dateien:
- `YYYY-MM-DD__system_status_de.md`
- `YYYY-MM-DD__morning_brief_de.md`
- `YYYY-MM-DD__evening_wrap_de.md`
- `YYYY-MM-DD__handover_de.md`
- `YYYY-MM__monthly_rollup_de.md`

## Sicherheitsgates
- Go/No-Go ist standardmäßig NO-GO.
- GO nur bei vollständig erfüllten Pflichtpunkten.
- Freigabedatei `REVENUE_APPROVED` nötig, sonst kein GO.

## Betriebs-Flags
- `REVENUE_OFF`: Panikknopf (stoppt Läufe)
- `REVENUE_LOCK`: Lauf-Sperre gegen Doppelstart
- `REVENUE_APPROVED`: explizite Freigabe-Datei

## Bekannte Umgebungsgrenze
- `schtasks` kann in manchen Umgebungen mit "Pfad nicht gefunden" fehlschlagen.
- Skripte sind darauf ausgelegt, transparent mit Fehler abzubrechen.
- Manuelle Läufe bleiben voll funktionsfähig.

## Nächste Schritte
1. Due Diligence + Review-Checklisten finalisieren.
2. Danach Go/No-Go neu berechnen.
3. Erst bei expliziter Freigabe in Richtung Upload-bereit weitergehen.
