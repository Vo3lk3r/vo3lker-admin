# NEXT WEEK CHECKLIST — 2026-W02 (Vo3lk3r)

Ziel der Woche:
A) Offene PRs mergen (nur wenn grün)
B) Nightly zuverlässig beobachten (Trend-Issue + Artefakte)
C) Eval-Pass-Rate verbessern (+3–5pp) ODER FailCount senken (-7 bis -12)

---

## 1) Täglicher Ablauf (10–15 Min) — Reihenfolge A → B → C

### A) PRs / Änderungen
- [ ] Offene PRs prüfen
- [ ] Nur grüne PRs mergen (Squash)
Commands:
- gh pr list --limit 10
- gh pr status
- gh pr checks <PR_NUM> --watch
- gh pr merge <PR_NUM> --squash -d

### B) Nightly Run prüfen (scheduled)
- [ ] Letzten scheduled Run finden
- [ ] Trend-Issue aktualisiert? ALERT/SPIKE?
Commands:
- gh run list --workflow eval-nightly.yml --event schedule --limit 1
- gh issue list --label nightly-trend --limit 1

### C) Quality (nur wenn du heute auch codest)
- [ ] pytest grün
Command:
- pytest -q --basetemp .pytest_tmp

---

## 2) Tägliche Metrik-Zeile (1 Zeile/Tag, 7 Tage = 7 Datenpunkte)

Template (einfach kopieren und pro Tag 1 Zeile ergänzen):
| Date | RunID | semantic_mode | dataset_type | overall_pass_rate | failCount | completion_fail | semantic_fail | data_int skip/count | datasets | Note |
|---|---:|---|---|---:|---:|---:|---:|---|---:|---|
| 2026-01-__ | ____ | fallback | artifactless | 33.3% | 47 | 18 | 29 | skip:80,count:0 | 80 | |

Artifact-Sanity (optional):
- gh run download <RUN_ID> -D _artifacts_latest

---

## 3) Alert/SPIKE Playbook (nur wenn 🔴/⚠️ auftaucht)

### 🔴 ALERT (Pass-Rate Drop >5pp)
- [ ] Prüfen: Welcher Evaluator ist schlechter geworden?
- [ ] Prüfen: dataset_type gewechselt?
- [ ] Ursache als 1 Ticket notieren (kurzer Satz + Link zum Run)

### ⚠️ SPIKE (FailCount x3)
- [ ] Prüfen: Parser/Format/Inputs geändert?
- [ ] Prüfen: fehlende Dependencies / Secrets / Timeouts?
- [ ] Falls nur 1 Ursache: Fix als Mini-PR

---

## 4) Fix-Plan (Mi/Do) — Top-Fail Kandidaten

### Fix 1: completion_rate.fail reduzieren (aktuell ~18)
Für artifactless:
- [ ] completion_rate sollte nicht "failen", wenn keine Artefakte erwartbar sind
- [ ] Erwartungslogik / Thresholds entsprechend dataset_type anpassen

### Fix 2: semantic_quality.fail reduzieren (aktuell ~29)
- [ ] Clarity-Scoring verfeinern (Reason Codes aus Failures nehmen)
- [ ] 1–2 kleine Heuristik-Fixes + Tests (keine großen Refactors)

---

## 5) Done-Kriterien (Freitag = Review)

A fertig:
- [ ] Keine offenen Blocker-PRs
- [ ] main CI grün

B fertig:
- [ ] 3 scheduled Nightly Runs hintereinander erfolgreich
- [ ] Trend-Issue aktualisiert sich zuverlässig

C fertig (realistisch):
- [ ] overall_pass_rate +3–5pp ODER FailCount -7 bis -12
- [ ] Kein dauerhafter 🔴 ALERT / ⚠️ SPIKE

---

## 6) Wochenrhythmus (praktisch)

Mo/Di:
- PRs mergen + Nightly checken

Mi/Do:
- Top-Fails fixen (2–3 kleine Fixes) + optional Nightly manuell triggern

Fr:
- Review: Metrik-Tabelle + kurze Zusammenfassung (Was besser? Was nächste Woche?)
