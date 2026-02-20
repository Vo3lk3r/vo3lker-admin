# STACK_DECISION

Stand: 2026-02-20
Status: Angenommen (lokaler Betrieb)

## Kontext
Dieses Repository betreibt lokale Agent- und Automations-Workflows (Git/DevOps/Security), mit Schwerpunkt auf sicherem, reproduzierbarem Betrieb unter Windows.

## Ziel
- Schnelle Time-to-Value ohne unnötige Plattformkomplexität
- Maximale lokale Kontrolle (kein externer Zwang)
- Klare Sicherheitsgrenzen (Secrets-Schutz, Safe-Git-Operationen, Auditierbarkeit)

## Entscheidung

### Primär-Stack
- Runtime: Python 3.13
- Betriebssystem-Fokus: Windows-first
- Shell-Orchestrierung: PowerShell 7
- Konfiguration: YAML (`config.yml`) mit sicheren Defaults
- Qualitätssicherung: `pytest`, optional `ruff`, `compileall`
- Scheduling: Windows Task Scheduler (lokal)
- Logging/Audit: Dateibasiert (`logs/`, `docs/audit/`)

### Sicherheitsprinzipien
- Allowlist-basierte Dateiverarbeitung
- Denylist-Globs für sensible/unerwünschte Artefakte
- Secret-Scan auf Dateiname, Inhalt und Diff-Heuristiken
- Keine destruktiven Git-Operationen (kein Force-Push, kein Rebase/Rewrite)
- Panic-Button via Marker-Datei (`AUTOPILOT_OFF`)

## Begründung
- Beste Passung zum bestehenden Repo und laufenden Skripten
- Geringer operativer Overhead für kleine Teams
- Sehr gute Testbarkeit und Nachvollziehbarkeit
- Hohe Sicherheit durch lokale Gates vor Commit/Push

## Trade-offs
- Python ist nicht maximal performant für CPU-lastige Hotpaths
- PowerShell ist stark auf Windows ausgerichtet (Portabilität nach Linux/macOS benötigt Zusatzarbeit)
- Dateibasierte Logs benötigen Disziplin bei Rotation/Archivierung

## Nicht empfohlen (aktuell)
- Frühe Microservices-Aufteilung
- Externe Orchestrierung/Cloud-first für lokale Sicherheitsflüsse
- Unnötig komplexe Agent-Frameworks ohne klaren Mehrwert

## Migrationspfad
1. Phase 1 (jetzt): Monolithischer lokaler Agent mit stabilen Gates
2. Phase 2: Klare Modulgrenzen (Scan, Plan, Checks, Commit/Push)
3. Phase 3: Selektive Entkopplung in Worker/Jobs bei Last- oder Teamwachstum

## Abbruch-/Notfall-Regeln
- Bei `AUTOPILOT_OFF`: keine Schreibaktionen, nur Status/Report
- Bei Secret-Fund, Deny-Match oder Regelverletzung: Commit/Push blockieren
- Bei inkonsistentem Zustand: nur Bericht erzeugen, keine riskanten Folgeaktionen

## Erfolgskriterien
- Reproduzierbare lokale Runs (`run-once`/`daemon`)
- Nachweisbare Audit-Spur je Ausführung
- Keine Secret-Leaks in Commits
- Stabile Qualitätstore vor jedem Push

## Nächste Schritte
1. P0-Backlog ableiten (`docs/STACK_BACKLOG.md`)
2. Verantwortlichkeiten pro Modul dokumentieren
3. Kennzahlen für Betrieb festlegen (Blockrate, Fehlerrate, Mean Time to Recover)
