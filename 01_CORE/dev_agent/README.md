# VO3LK3R Dev Agent

Diese Schicht bildet die Grundlage fuer ein selbstaufbauendes Dev-Agent-System.

## Zweck

- den Grundzustand des Dev-Agent-Systems sichtbar machen
- die Kernartefakte zentral pruefen
- einen kleinen, sicheren Bootstrap-Lauf bereitstellen

## Einstieg

- `.\run_dev_agent_bootstrap.ps1`
  Erzeugt oder aktualisiert System-Map, Agent-Registry, State Engine, Observability und Dev-Agent-Status.
- `.\run_dev_agent_status.ps1`
  Schreibt den aktuellen SSOT-Status nach `01_CORE\dev_agent\data\dev_agent_status.json`.
- `.\run_dev_agent_verify.ps1`
  Prueft die Foundation-Artefakte und schreibt JSON- und Markdown-Reports.

## Daten

- `data\dev_agent_status.json`
  Aktueller Gesamtstatus.
- `data\latest.json`
  Zeiger auf den letzten Statuslauf.
- `data\history.jsonl`
  Verlauf der Statuslaeufe.
- `data\verify_report.json`
  Letzter strukturierter Verify-Report.
- `data\verify_report.md`
  Letzter lesbarer Verify-Report.
- `data\verify_latest.json`
  Zeiger auf den letzten Verify-Lauf.

## Statusmodell

- `ok`: alle Kernartefakte vorhanden und frisch
- `stale`: Artefakte vorhanden, aber zu alt
- `degraded`: mindestens ein Kernartefakt fehlt

## Verify-Modell

- `pass`: Pruefung erfolgreich
- `warn`: Artefakt vorhanden, aber inhaltlich oder zeitlich auffaellig
- `fail`: Artefakt fehlt oder ist ungueltig
