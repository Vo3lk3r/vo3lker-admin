# YouTube Factory Task List (14 Tage)

Empfehlung: WIP strikt auf `1` halten und taeglich nur die naechste hoechste Prioritaet ziehen.

## Board
| ID | Prioritaet | Bereich | Task | Status | Owner | DoD |
| --- | --- | --- | --- | --- | --- | --- |
| T01 | P0 | Data/Conversion | Event-Backfill fuer `style/topic` in Conversion-Winnern | todo | VO3LK3R | `conversion_report.json` ohne `style=unknown` in Top-Winners |
| T02 | P0 | Batch Routing | Winner-Style Routing end-to-end verifizieren | todo | VO3LK3R | `batch_last.json` zeigt Winner-Core-Style priorisiert |
| T03 | P0 | Monetization Gate | Conversion Gate stufenweise auf `87` anheben | todo | VO3LK3R | 3 Batch-Runs in Folge ohne Gate-Fail bei neuem Threshold |
| T04 | P0 | Live Signals | Daily Live-Event-Capture Plan fahren (+10 Events/7d) | todo | VO3LK3R | `conversion_report_live.json` events_total +10 gg. Baseline |
| T05 | P0 | CTA/Funnel | CTA-Link A/B (Description vs Pin) auswerten | todo | VO3LK3R | Gewinner-Variante mit hoeherer Click->Lead-Rate dokumentiert |
| T06 | P0 | Offers | Top-2 Winner Offers finalisieren (Preis/Nutzen/CTA) | todo | VO3LK3R | Offer-Map je Winner-Run in Ops-Doc vorhanden |
| T07 | P1 | Creative Ops | Thumbnail-Experiment nur fuer Winner-Styles fokussieren | todo | VO3LK3R | `thumbnail_experiment.json` nur Top-Styles |
| T08 | P0 | Reliability | Quarantine-Recovery taeglich pruefen (Ziel: 0) | todo | VO3LK3R | `quarantine_runs == 0` bleibt 7 Tage stabil |
| T09 | P1 | Reliability | Process-Hygiene 7-Tage-Trend in Digest erweitern | todo | VO3LK3R | Trendblock mit stale/orphan Verlauf vorhanden |
| T10 | P0 | Recovery | Conversion-Gate-Fallback: auto `batch -Limit 1` | todo | VO3LK3R | reproduzierbarer Fallback im Master dokumentiert |
| T11 | P1 | Quality Gates | Publish/Live Gap reduzieren (`live_ready_rate >= 0.9`) | todo | VO3LK3R | 3 Runs in Folge `live_ready_rate >= 0.9` |
| T12 | P1 | Ops Governance | Weekly-Decision Action Tracker einfuehren | todo | VO3LK3R | `weekly_action_tracker.json` wird pro Run aktualisiert |
| T13 | P0 | Digest | Cashflow-Path immer mit konkretem `run_id + style` | todo | VO3LK3R | Digest ohne leere Style-Felder |
| T14 | P1 | Monetization Audit | Offer-Conversion Subscore in Audit integrieren | todo | VO3LK3R | `monetization_audit.json` enthaelt `offer_conversion_signal` |
| T15 | P1 | Scheduler/Ops | 24/7 Scheduler Health Check automatisieren | todo | VO3LK3R | taegliches Scheduler-Statusprotokoll im Output |
| T16 | P0 | Milestone | Conversion Readiness >= 90 stabilisieren | todo | VO3LK3R | 3 aufeinanderfolgende Runs mit `>=90` |
| T17 | P1 | QA Regression | Top-Fail-Reasons dauerhaft auf `none` halten | todo | VO3LK3R | `quality_regression` 7 Tage ohne neue Top-Fails |
| T18 | P1 | Winner Logic | Revenue Winner Pick nur mit validen live sales | todo | VO3LK3R | stricter Filter aktiv, Entscheidung nachvollziehbar |
| T19 | P2 | Runtime | Recovery-Kostenzeit in Runtime Guard sichtbar machen | todo | VO3LK3R | neue Recovery-Metrik in `runtime_budget_guard.json` |
| T20 | P1 | Executive Reporting | Daily 1-Min Executive Report erzeugen | todo | VO3LK3R | kompaktes Tagesfile mit `scale/hold/optimize` |

## Daily Pull Reihenfolge (Empfohlen)
1. T01
2. T03
3. T04
4. T05
5. T16

## Status-Regeln
- `todo`: noch nicht begonnen.
- `in_progress`: exakt 1 Task gleichzeitig.
- `done`: DoD nachweislich erfuellt (Datei/Report/Metric vorhanden).

## Wochenziel
- Ende Woche 1: `quarantine_runs=0` stabil + `conversion_gate=pass` stabil.
- Ende Woche 2: `conversion_readiness>=90` stabil + `live_ready_rate>=0.9`.
