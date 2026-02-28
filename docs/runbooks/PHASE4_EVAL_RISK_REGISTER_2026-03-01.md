# PHASE4_EVAL_RISK_REGISTER_2026-03-01.md

Status: ACTIVE  
Datum: 2026-03-01  
Scope: Phase-4 P4-08 (`Risiko-Register fuer verbleibende Eval-Luecken`)

## Zweck

- Offene Evaluierungsrisiken in Phase 4 explizit erfassen.
- Risiken mit Owner, Massnahme, Zieltermin und Review-Zyklus steuern.

## Risiko-Register

| ID | Risiko | Evidenz | Impact | Eintritt | Prioritaet | Massnahme | Owner | Zieltermin | Status |
|---|---|---|---|---|---|---|---|---|---|
| R-EVAL-001 | Full-Mode-Passrate nicht als stabiler Gate-Wert nachgewiesen | `docs/runbooks/PHASE4_READINESS_REPORT_2026-02-28.md` (Hinweis auf separate Full-Mode-Optimierung) | Mittel | Mittel | HIGH | Woechentliche Full-Mode-Serie (`tools/phase4_stability_series.py`) und Trend-Dokumentation | Eval Maintainer | 2026-03-31 | Open |
| R-EVAL-002 | Semantic-Quality-Streuung zwischen `fallback` und `azure` beeinflusst Vergleichbarkeit | `eval/results/evaluation_summary.json`, `docs/NIGHTLY_EVAL_PATCHES.md` | Mittel | Mittel | MED | Einheitliche Vergleichsfenster (Modus je Run dokumentieren), Mode-Tag in Abnahmereports erzwingen | Eval Maintainer | 2026-03-20 | Open |
| R-EVAL-003 | Historische Baselines uneinheitlich (z. B. 46.4% Legacy-Referenzen) koennen Fehlinterpretationen erzeugen | `reports/FINAL_EXPERT_REPORT.md`, `docs/runbooks/EVAL_PASSRATE_ACCEPTANCE_2026-02-28.md` | Mittel | Hoch | MED | SSOT-Baseline fuer Phase 4 in einem kanonischen Report fixieren und Legacy-Baselines klar als historisch markieren | Ops + Eval | 2026-03-15 | Open |
| R-EVAL-004 | CI-Billing-Blocker verhindert regelmaessige externe Gate-Ausfuehrung | Mehrere PR-Checks mit Billing-Annotation (Actions Runs) | Hoch | Hoch | HIGH | Bis Billing-Fix: lokale/Manual-Gate-Protokolle (Preflight, Drill, Flaky) weiterfuehren und in Governance referenzieren | Repo Owner | 2026-03-07 | Open |
| R-EVAL-005 | Performance-Governance-Threshold-Tuning noch ohne mehrwoechige Trendvalidierung | `config/performance_governance_thresholds.json`, `docs/runbooks/PERFORMANCE_GOVERNANCE_TUNING_ACCEPTANCE_2026-03-01.md` | Mittel | Mittel | MED | 4-Wochen-Trendreview (P95/Hashing/Cache) und ggf. Re-Tuning dokumentieren | Ops | 2026-03-29 | Open |

## Review-Zyklus

- Turnus: monatlich (erster Werktag, UTC)
- Pflicht-Eingaben pro Risiko:
  - `Status` (`Open`, `Mitigating`, `Closed`)
  - aktueller Nachweis-Pfad
  - Delta seit letzter Review

## Abschlusskriterien je Risiko

- Eindeutige Evidence fuer Zielerfuellung vorhanden
- Kein offener blocker auf Phase-4-Betrieb oder Phase-5-Entry
- Entscheidung im Ledger per Update/Follow-up dokumentiert
