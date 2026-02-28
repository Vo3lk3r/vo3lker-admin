# PHASE4_GO_NO_GO.md

Status: Draft
Datum: 2026-02-28
Scope: Phase-4-Aktivierung

## Ziel

Formale, reproduzierbare Entscheidung, ob der Übergang von Phase 3 nach Phase 4 freigegeben wird.

## Nutzung

1. Für jedes Kriterium `YES` oder `NO` setzen.
2. Evidenz-Pfad dokumentieren.
3. Owner und Datum eintragen.
4. Nur bei 10/10 `YES` ist `GO` erlaubt.

## Go/No-Go Checkliste

| # | Kriterium | Status (YES/NO) | Evidenz (Pfad/Link) | Owner | Datum |
|---|-----------|------------------|---------------------|-------|-------|
| 1 | Eval-Pass-Rate >= 70% in reproduzierbaren Runs |  |  |  |  |
| 2 | 20 stabile Multi-Agent-Läufe ohne kritischen Fehler |  |  |  |  |
| 3 | Shared-State-Verträge versioniert + validiert |  |  |  |  |
| 4 | CI-Blocking-Gates für lint/tests/quality/evaluators aktiv |  |  |  |  |
| 5 | Performance-Governance als Gate für Kernpfade aktiv |  |  |  |  |
| 6 | Incident/Recovery/Rollback-Runbooks vollständig |  |  |  |  |
| 7 | End-to-End Tracing/TRACEPARENT über Agent-Grenzen verifiziert |  |  |  |  |
| 8 | Flaky-Test-Quote <= 2% (letzte 50 CI-Runs) |  |  |  |  |
| 9 | Decision-Ledger-Eintrag für Go/No-Go vorhanden |  |  |  |  |
|10 | Release-Readiness (Tag, Changelog, Rollout-Kommunikation) abgeschlossen |  |  |  |  |

## Mindest-Evidenz pro Kriterium

- Test-/Eval-Ergebnisse als Datei im Repo oder CI-Artefakt.
- Konkrete Run-ID, Commit SHA oder Report-Datei.
- Keine Freitext-Bestätigung ohne Nachweis.

### Beispiel: Stabilitätsserie (Kriterium #2)

```powershell
python tools/phase4_stability_series.py --runs 20 --label phase4-multi-agent -- `
  pwsh ./vo3lkr.ps1 verify -SkipStatepack
```

Erwartete Evidenz:
- `reports/phase4/<timestamp>__phase4-multi-agent/summary.json`
- `reports/phase4/<timestamp>__phase4-multi-agent/summary.md`

## Entscheidungsblock

- Gesamtstatus: `GO` / `NO_GO`
- Begründung (kurz):
- Risiken bei `GO`:
- Risiken bei `NO_GO`:
- Entscheider:
- Entscheidungsdatum:

## Follow-up bei NO_GO

1. Offene Kriterien mit Owner versehen.
2. Zieltermin je Kriterium setzen.
3. Re-Review-Termin festlegen.

## Follow-up bei GO

1. Phase-4-Aktivierungs-PR erstellen.
2. Status in `README.md`, `STATUS_REPORT.md`, `NEXT_10_TASKS.md` aktualisieren.
3. Decision-Ledger-Eintrag auf `CLOSED` setzen (Outcome dokumentieren).
