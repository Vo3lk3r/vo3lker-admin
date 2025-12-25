# Vo3lk3r – Quality Policy (Problems-Policy) v1

Ziel: Stabilität vor Schönheit. Autopilot bleibt grün. Keine Silent-Fails. Deterministische Outputs.

## 1) Prioritätsklassen

### A — Muss fixen (Blocker)
Fix sofort / vor jedem Release.
Typische A-Fälle:
- Unhandled Exceptions bei File I/O (open/read/write/json/csv)
- Pfadfehler (rel/abs, Windows/Posix, Path/str-Mix)
- None-Zugriffe (AttributeError auf evtl. None)
- KeyError/IndexError bei externen Daten (SSOT CSV/JSON)
- Nicht-deterministische Auswahl (z. B. latest file ohne Sortierung)
- Race/Locking-Probleme bei Parallelruns

Regel: Externe Inputs validieren. Klarer Fehlertext. Kein stilles Weiterlaufen.

### B — Sollte fixen (Qualität/Verständlichkeit)
Fix, wenn du im Modul arbeitest.
- Zu breite except-Blöcke
- Logging fehlt an kritischen Stellen
- Uneinheitliche Return-Typen in Kern-Orchestrierung
- Duplicate Path/Registry Logic

Regel: Keine bare `except:`. Prefer `except Exception as e:` + klare Message.

### C — Kann warten (Style/Lint/Type)
Batch-Fixes (z. B. wöchentlich).
- unused imports, line length, docstrings, typing cosmetics

### D — Nicht fixen (bewusst)
- Über-typing dynamischer JSON-Blobs
- Test-Lint ohne Runtime-Nutzen
- “Complexity” Warnungen ohne praktischen Schaden

## 2) Modulspezifische Strenge

### Kernmodule (A/B strikt)
- src/compliance_snapshot.py
- src/case_pack.py
- src/config.py
- src/queue_processor.py (falls Orchestrator)

Regeln:
- Keine Silent-Fails
- SSOT/Registry: Validierung + eindeutige Meldung
- Determinismus: Sortierung und feste Auswahlregeln

### Builder/Output-Module (B/C locker)
- src/legal_render.py, src/invoice_build.py, src/product_build.py, src/vo3lkr_template_pdf.py

Regeln:
- Korrektheit > Style
- Lint nur, wenn es Wartung/Fehlersuche erleichtert

### Tests (C/D großzügig)
- tests/*

Regeln:
- Tests pragmatisch ok, solange deterministisch
- Keine Beauty-Refactors in Tests

## 3) Definition of Done

### “Production Work” Minimum
- A = 0 (keine Blocker)
- B in Kernmodulen nur, wenn nicht riskant
- C/D egal

### Release-Qualität (v1.0)
- A = 0
- B in Kernmodulen = 0
- C reduziert (nicht zwingend 0)

## 4) Standard-Workflow

Täglich (oder vor Merge):
1) pwsh ./vo3lkr.ps1 verify -CI
2) Wenn fail -> Fix A
3) Wenn ok -> weiter

Optional: quality gate laufen lassen:
- python tools/quality_gate.py --strict
