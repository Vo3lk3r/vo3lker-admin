# Post-Install (v1.2)

## 1) ideas_queue.csv füllen
Pfad nach Installation:
`<TARGET>\01_SYSTEM\CO_WORKER\05_SSOT\ideas_queue.csv`

Mindestens 1 Zeile ausfüllen.

## 2) Generator laufen lassen (Windows)
```powershell
$CW="<TARGET>\01_SYSTEM\CO_WORKER"
python "$CW\08_RUNNER\autogen_reports.py" --ideas "$CW\05_SSOT\ideas_queue.csv" --outdir "$CW\99_OUT" --week "KW-XX"
```

## 3) Ergebnis prüfen
- `99_OUT\weekly_report.md`
- `99_OUT\candidates\<idea_id>\decision.md`
- `99_OUT\products_register_proposed.csv`
