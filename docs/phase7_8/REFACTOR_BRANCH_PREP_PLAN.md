# Refactor Branch Prep Plan

## Ziel
Saubere Vorbereitung eines Refactor-Branches ohne laufende Autopilot-Jobs zu stoeren.

## Scope
- Nur Struktur/Qualitaet, keine Funktionsaenderung im ersten Schritt.
- Fokus: `autopilot_master`, `youtube_factory` QA/Gates, Telegram Ops.

## Schritte
1. Baseline Snapshot sichern (`IST_ZUSTAND_CHATGPT.md` + aktuelle Gate-Artefakte).
2. Refactor-Backlog aus Quarantine + Digest ableiten.
3. Modulgrenzen dokumentieren:
   - runner orchestration
   - gates/readiness
   - alerting/telegram
4. Testmatrix definieren:
   - unit (gates, fallbacks)
   - integration (daily/batch summaries)
5. Branch-Strategie:
   - kleine sequenzielle PRs
   - jede PR mit klarer rollback note

## PR Reihenfolge (empfohlen)
1. `refactor/gate-interfaces`
2. `refactor/transcript-policy`
3. `refactor/telegram-ops-contract`
4. `refactor/digest-contracts`

## Exit Criteria
- Kein Regressionsanstieg in `hard_failed_steps`.
- `latest_status=ok` bleibt stabil ueber 3 Runs.
- Alle neuen Tests gruen.
