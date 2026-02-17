# VO3LK3R Role, Skill, Capability Matrix

## Zweck
Dieses Dokument ist die operative SSOT fuer Rollen, Skills, Faehigkeiten und Verantwortungen fuer den 24/7 YouTube-Autopilot.

## Rollenmodell (Uebernommen)
| Rolle | Primärziel | Kern-KPIs | Automationsgrad | Owner |
| --- | --- | --- | --- | --- |
| SRE/Platform Engineer | Stabiler 24/7 Betrieb | hang_rate, stale_lock_count, run_success_rate | Hoch | System + Codex |
| MLOps/LLMOps Engineer | Modell/Pipeline-Qualitaet | qa_pass_rate, drift_events, fallback_rate | Mittel-Hoch | System + Codex |
| Growth/Monetization Analyst | Umsatzhebel steuern | CTR, CVR, revenue_per_run, conversion_readiness | Mittel | System + Codex |
| YouTube Content Strategist | Retention + Hook-Staerke | avg_watch_signal, hook_quality, packaging_score | Mittel | System + Codex |
| Video Pipeline Engineer | Render-/Audio-Stabilitaet | lufs_ok_rate, caption_pacing_ok_rate, render_fail_rate | Hoch | System + Codex |
| Data Engineer | Datenqualitaet sichern | live_event_share, schema_error_rate, report_latency | Hoch | System + Codex |
| QA/Release Engineer | Harte Release-Gates | publish_ready_rate, live_ready_rate, gate_fail_rate | Hoch | System + Codex |
| Security Engineer | Secret- und Token-Sicherheit | secret_incidents, token_age_compliance, auth_fail_rate | Mittel | System + Codex |
| Product Ops Manager | Priorisierung + WIP-Kontrolle | cycle_time, fail_streak, backlog_age | Mittel | System + Codex |
| Prompt/Knowledge Librarian | Wiederverwendbare Muster | reuse_rate, prompt_regression_rate, style_win_rate | Mittel | System + Codex |

## Skill-Stack (Pflicht)
1. Runtime-Hardening: pid-lock heartbeat, watchdog, process-tree cleanup.
2. QA-Gating: publish/live gates, blindspot audit, runtime budget guard.
3. Monetization Ops: conversion events, winner pick, weekly decision report.
4. Content Engine: style allocator, hook templates, thumbnail experiments.
5. Data Ops: tiered attribution (live/imported/synthetic), cohort reports.
6. Security Ops: OAuth hygiene, env-only secrets, token lifecycle checks.
7. Release Ops: smoke + targeted tests + safe fallback chain.
8. Digest Ops: morning digest als single-pane-of-glass.

## Faehigkeiten, die ab jetzt als Standard gelten
- Selbstheilung bei stale locks.
- Automatische Erkennung und Bereinigung von orphan/zombie Prozessen.
- Deterministische Step-Timeouts pro Modus/Step.
- Fallback-Kaskaden statt Blocker.
- Gewinn-orientierte Priorisierung ueber Winner-Pick + Weekly Decision.
- Stufenweise Gate-Verschaerfung statt harter Spruenge.
- Live-Signal-Validierung vor aggressivem Scaling.

## Effektivitaets-Freigaben (dauerhaft empfohlen)
1. Dauerfreigabe fuer `pwsh ./tools/*`.
2. Dauerfreigabe fuer `.venv\Scripts\python.exe tools/*`.
3. Dauerfreigabe fuer `.venv\Scripts\python.exe -m youtube_factory.pipeline.*`.
4. Dauerfreigabe fuer `.venv\Scripts\python.exe -m pytest tests/youtube_factory/*`.
5. Dauerfreigabe fuer geplante Scheduler-Aufrufe (`schtasks` read/change/create).
6. `timeout_seconds` bis 600 Minuten fuer Batch/Daily.
7. Batch-Aktionsfenster bis 300 Minuten.
8. Commit-Lane fuer `tools/`, `docs/youtube_factory/`, `youtube_factory/`.

## Arbeitsmodus (ab sofort)
- WIP = 1 pro kritischem Fix.
- Erst Stabilitaet, dann Scale.
- Keine Skalierung bei `blindspot_audit=block_scale`.
- Tagesroutine: `batch -> reports -> digest -> decision`.

## Operative Reihenfolge (immer gleich)
1. Process Hygiene.
2. Runtime Budget Guard.
3. Publish/Live Gates.
4. Conversion + Revenue Winner Pick.
5. Weekly Decision + Gate Escalation.
6. Naechste Batch-Iteration.

## 14-Tage Fokus
1. Zombie/Hang-Rate gegen 0.
2. publish_ready_rate >= 0.9 stabil.
3. live_ready_rate >= 0.6 stabil.
4. conversion_readiness >= 90.
5. Quarantine-Fehler `lufs_ok` und `caption_pacing_ok` halbieren.

## Done-Kriterium fuer "System optimiert"
- 7 aufeinanderfolgende Master-Runs ohne Hard-Fail.
- Keine stale locks > 24h.
- Keine unkontrollierten orphan-Prozesse.
- Weekly Decision bleibt `scale` oder `optimize`, nicht `hold`.
- Umsatzsignale wachsen ueber reale live events, nicht synthetic.
