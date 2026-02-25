# Operations Runbook – Revenue Engine SAFE MODE (DE)

## Ziel
Tägliche Vorbereitung mit klaren Gates, ohne Veröffentlichung.

## Standardlauf (empfohlen)
```powershell
pwsh -File .\tools\revenue_safe_run_once.ps1
```
Kurzstart:
- `README_REVENUE_QUICKSTART_DE.md`

## One Command (kompletter Tageslauf)
```powershell
pwsh -File .\tools\revenue_all_in_one.ps1 -NoMirror
```
Enthält:
- Fallback SAFE-Lauf
- Daily Bundle
- System-Status

## Ohne Mirror-Kopie
```powershell
pwsh -File .\tools\revenue_safe_run_once.ps1 -NoMirror
```

## Fallback ohne Task-System (empfohlen bei schtasks-Problemen)
```powershell
pwsh -File .\tools\revenue_manual_fallback.ps1 -NoMirror
```
Enthält automatisch:
- SAFE-One-Run
- finalen Doctor-Bericht nach Lock-Entfernung
- Weekly-Review
- Morning Brief
- Evening Wrap

Panikknopf:
- Datei `REVENUE_OFF` im Repo-Root anlegen -> Lauf stoppt sofort.

Konkurrenzschutz:
- Datei `REVENUE_LOCK` wird während des Laufs gesetzt und am Ende entfernt.

## Einzelkommandos
Einmaliger Publish-Lauf (kontrolliert, default Dry-Run):
```powershell
pwsh -File .\tools\revenue_publish_once.ps1 -PackageId RQ-001 -VideoFile "C:\Pfad\video.mp4" -Title "Titel"
```

Echter Upload (nur mit expliziter Freigabe):
```powershell
pwsh -File .\tools\revenue_publish_once.ps1 -PackageId RQ-001 -VideoFile "C:\Pfad\video.mp4" -Title "Titel" -Execute
```

Gate-Check:
```powershell
pwsh -File .\tools\revenue_gate_check.ps1
```

Tagesstatus:
```powershell
pwsh -File .\tools\revenue_daily_status.ps1
```

Verlauf aktualisieren:
```powershell
pwsh -File .\tools\revenue_append_history.ps1
```

Go/No-Go aus Checklisten neu berechnen:
```powershell
pwsh -File .\tools\revenue_review_apply.ps1
```

Diagnosebericht erzeugen:
```powershell
pwsh -File .\tools\revenue_doctor.ps1
```

Wochenreview erzeugen:
```powershell
pwsh -File .\tools\revenue_weekly_review.ps1
```

Monats-Rollup erzeugen:
```powershell
pwsh -File .\tools\revenue_monthly_rollup.ps1
```

Morning Brief erzeugen:
```powershell
pwsh -File .\tools\revenue_morning_brief.ps1 -NoMirror
```

Evening Wrap erzeugen:
```powershell
pwsh -File .\tools\revenue_evening_wrap.ps1 -NoMirror
```

Daily Bundle (Morning + Evening + Handover):
```powershell
pwsh -File .\tools\revenue_daily_bundle.ps1 -NoMirror
```
Hinweis: Bei gesperrtem Desktop-Mirror nutzt das Bundle automatisch den lokalen Fallback
`reports/revenue_engine/mirror/`.

System-Status (1 Datei) erzeugen:
```powershell
pwsh -File .\tools\revenue_system_status.ps1
```

Befehlsliste anzeigen:
```powershell
pwsh -File .\tools\revenue_print_commands.ps1
```

Defaults wiederherstellen (Flags zurücksetzen):
```powershell
pwsh -File .\tools\revenue_restore_defaults.ps1
```

Dry-Run:
```powershell
pwsh -File .\tools\revenue_restore_defaults.ps1 -DryRun
```

Topic -> Script Entwurf erzeugen:
```powershell
python .\tools\revenue_topic_to_script.py --topic "KI-Workflow für Einsteiger" --audience "Einsteiger"
```

Task installieren (täglich):
```powershell
pwsh -File .\tools\install_revenue_schtask.ps1
```

Task entfernen:
```powershell
pwsh -File .\tools\uninstall_revenue_schtask.ps1
```

All-in-One Task installieren:
```powershell
pwsh -File .\tools\install_revenue_allinone_schtask.ps1
```

All-in-One Task entfernen:
```powershell
pwsh -File .\tools\uninstall_revenue_allinone_schtask.ps1
```

## Erwartete Artefakte
- `reports/revenue_engine/YYYY-MM-DD__gate_check_de.md`
- `reports/revenue_engine/YYYY-MM-DD__status_revenue_de.md`
- `reports/revenue_engine/history/revenue_history.jsonl`
- `reports/revenue_engine/history/weekly_summary_de.md`

Hinweis zur Versionierung:
- Laufreports bleiben lokal (`reports/` ist im Repo ignoriert).
- Versioniert werden nur Skripte, Runbooks, Vorlagen und Checklisten.

## Entscheidungslogik
- Standard: NO-GO
- GO (nur Upload-bereit) erst bei vollständig erfüllten Pflichtpunkten
- Veröffentlichung bleibt gesperrt bis explizite Freigabe

## Risiken
- MED: manuelle Due Diligence offen
- HIGH: aggressive Claims, fehlende Kennzeichnung, unklare Produktdaten

## Nächste Schritte
1. Due Diligence manuell komplettieren.
2. Reviews V1/V2 final abhaken.
3. Gate-Check erneut laufen lassen.
