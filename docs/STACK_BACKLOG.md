# STACK_BACKLOG

Stand: 2026-02-20
Bezug: `STACK_DECISION.md`

## Prioritäten-Übersicht
- P0: Betriebsstabilität und Sicherheitsbasis (sofort)
- P1: Skalierbarkeit und bessere Bedienbarkeit (kurzfristig)
- P2: Reifegrad/Optimierung (mittelfristig)

## P0 (Sofort)

### 1) Sicherheits-Gates vollständig erzwingen
- Umfang:
  - Secret-Scan auf Dateiname, Inhalt, Diff
  - Allowlist/Denylist strikt anwenden
  - Dateigrößenlimit prüfen
  - Commit/Push bei Verstoß blockieren
- Aufwand: M
- Abhängigkeiten: Konfiguration vorhanden (`config.yml`)
- Done:
  - Verstöße führen reproduzierbar zu Block + deutschem Report
  - Keine Umgehung über Standard-CLI-Pfade

### 2) Run-once Betriebsstabilität
- Umfang:
  - Locking gegen parallele Läufe
  - Panic-File (`AUTOPILOT_OFF`) hart prüfen
  - Saubere Exit-Codes und Fehlermeldungen
- Aufwand: S
- Abhängigkeiten: keine
- Done:
  - Doppelläufe werden verhindert
  - Panic stoppt Schreibaktionen immer

### 3) Audit-Standard festziehen
- Umfang:
  - Einheitliches Audit-Logformat
  - täglicher Status-JSON und deutscher MD-Report
  - klare Felder: Zeit, Aktion, Ergebnis, Risiko, Nächste Schritte
- Aufwand: S
- Abhängigkeiten: Logging-Basis
- Done:
  - Pro Lauf entstehen nachvollziehbare Artefakte
  - Berichte sind für Ops nutzbar ohne Code-Lesen

### 4) Pflicht-Checks vor Push
- Umfang:
  - `pytest` verpflichtend (konfigurierbar)
  - optional `ruff`
  - `compileall` als schnelle Konsistenzprüfung
- Aufwand: S
- Abhängigkeiten: Testumgebung
- Done:
  - Push ohne erfolgreiche Pflicht-Checks nicht möglich

## P1 (Kurzfristig)

### 5) Drift-Guard Integration
- Umfang:
  - Root-Drift-Erkennung (Preview/Snapshot/Temp)
  - sichere Quarantäne per zielgerichtetem `git stash push -u -- <paths>`
  - lokale Stabilisierung via `.git/info/exclude`
- Aufwand: M
- Abhängigkeiten: Drift-Skill/Script
- Done:
  - Wiederholte Runs bleiben konsistent
  - Kein globales Stash-all

### 6) CLI-Ergonomie und Diagnose
- Umfang:
  - `doctor` mit klaren Reparaturhinweisen
  - `plan` erklärt blockierende Gründe sauber
  - durchgehend deutsche Endnutzerausgaben
- Aufwand: S
- Abhängigkeiten: keine
- Done:
  - Operator kann Blocker in <10 Minuten beheben

### 7) Windows Task Lifecycle härten
- Umfang:
  - Install/Uninstall-Skripte mit Idempotenz
  - Validierung, ob Task korrekt im User-Kontext läuft
- Aufwand: S
- Abhängigkeiten: Task-Skripte
- Done:
  - Mehrfaches Installieren/Entfernen ohne Seiteneffekte

## P2 (Mittelfristig)

### 8) Metriken und Trendauswertung
- Umfang:
  - Kennzahlen: Blockrate, Check-Fehlerrate, mittlere Laufzeit
  - Wochen-/Monatsauswertung aus Audit-Daten
- Aufwand: M
- Abhängigkeiten: stabile Audit-Felder
- Done:
  - Trends und Hauptursachen sind sichtbar

### 9) Modulare Entkopplung
- Umfang:
  - Scan, Plan, Check, Commit/Push als klar getrennte Module
  - definierte Schnittstellen und Test-Doubles
- Aufwand: M
- Abhängigkeiten: P0 stabil
- Done:
  - Module isoliert testbar und austauschbar

### 10) Recovery-Playbooks
- Umfang:
  - Standardabläufe für häufige Blocker dokumentieren
  - schnelle Wiederanlaufpfade (ohne Sicherheitsverlust)
- Aufwand: S
- Abhängigkeiten: echte Betriebsfälle
- Done:
  - Wiederherstellung ohne Ad-hoc-Entscheidungen

## Risiken und Gegenmaßnahmen
- Risiko: False Positives bei Secret-Scans
  - Maßnahme: Redaction + präzise Fundstellen + Override nur explizit
- Risiko: Drift durch externe Tools
  - Maßnahme: Drift-Guard + lokales Exclude + zielgerichtetes Stash
- Risiko: Operativer Blindflug
  - Maßnahme: Pflichtberichte, klare Exit-Codes, täglicher Status

## Empfohlene Reihenfolge (2 Wochen)
1. P0.1 Sicherheits-Gates
2. P0.2 Run-once Stabilität
3. P0.4 Pflicht-Checks
4. P0.3 Audit-Standard
5. P1.5 Drift-Guard Integration
6. P1.6 CLI-Diagnose

## Nächste Schritte
1. P0.1 als erstes umsetzen und mit Smoke-Tests absichern
2. Danach P0.2/P0.4 im selben Sprint
3. Zum Sprint-Ende: Audit-Auswertung und P1-Plan finalisieren
