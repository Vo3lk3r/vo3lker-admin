# IST-ZUSTAND Snapshot (for ChatGPT)
## 0) Metadata (date/time, repo root, branch if available)
- generated_at: 2026-02-14T16:21:35.9531806+01:00
- repo_root: C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check
- branch: feat/phase-8.1-8.2-evaluator-governance
- head: 21cdaa5e
- platform: Windows + PowerShell + Python venv

## 1) High-level architecture (5-12 bullets)
- Monorepo mit Core-Orchestrator (`vo3lkr.ps1`) plus mehreren spezialisierten Pipelines (Audit, Verify, Autopilot, YouTube Factory).
- Zwei Haupt-Ebenen: `src/` (Produktionslogik, Agents, Governance, Memory, Security) und `tools/` (Ops/Automation/Reports/Gates).
- YouTube-Factory ist ein eigener Produktionsstack (`youtube_factory/*`) mit Stufen: Script -> TTS -> Transcription -> Editing -> QA -> Packaging -> Upload Kit.
- Master-Autopilot (`tools/autopilot_master.ps1`) orchestriert Modi `daily|batch|qa-only|recovery` mit Gates, Circuit-Breaker, Locking, Retention, Reports.
- Morning-Digest (`tools/morning_digest.ps1`) ist der zentrale Lagebericht über Quality/Monetization/Conversion/Gates/Stability.
- Monetization-Entscheidungen laufen über mehrere Gates: conversion, publish readiness, live signal, final cut, blindspot.
- Telegram ist als Ops-Kanal integriert (Alerts, Digest, Command Bot, Approval-Flows).
- Docker-Desktop-Tooling ist vorhanden (doctor, compose lint, health checks, prune, volume backup/restore).
- CI/CD ist breit aufgestellt (`.github/workflows/*`) inkl. smoke/quality/security/eval/release.
- SSOT-/Policy-Layer ist stark ausgebaut (`docs/policies`, `docs/ssot`, `01_SYSTEM/registers`).

## 2) Folder map (2 levels deep)
- `.github/`
  - `agents/`, `workflows/`
- `01_SYSTEM/`
  - `registers/`, `schemas/` (siehe Repo-Struktur)
- `src/`
  - `agents/`, `governance/`, `memory/`, `security/`, `orchestration/`, `tools/`, `ui/`, `utils/`, `connectors/`, `analytics/`, `optimization/`, `testing/`
- `youtube_factory/`
  - `pipeline/`, `qa/`, `packaging/`, `script/`, `tts/`, `transcription/`, `editing/`, `visuals/`, `captions/`, `runs/`
- `tools/`
  - Kern-Orchestrierung + 100+ Ops/Reporting/Gating-Skripte inkl. Telegram/Docker/YouTube
- `docs/`
  - `policies/`, `runbooks/`, `ssot/`, `youtube_factory/`, `phase7_8/`, `workflows/`, `archive/`, `agents/`
- `tests/`
  - `core/`, `smoke/`, `youtube_factory/`, `integration/`, `compliance/`, `dashboard/`, `connectors/`, `eval/`
- `output/`
  - laufende Artefakte für Autopilot, Audit, Digests, Reports

## 3) Key modules & status (table: module | purpose | current status | evidence file)
| module | purpose | current status | evidence file |
|---|---|---|---|
| `vo3lkr.ps1` | global CLI entrypoint | aktiv, viele Commands vorhanden | `vo3lkr.ps1` |
| `tools/autopilot_master.ps1` | Master-Orchestrierung + Gates | aktiv, aber letzter Lauf `fail` | `output/autopilot/master/latest.json` |
| `tools/morning_digest.ps1` | täglicher Systemstatus | aktiv, aktuell kritische Fail-Streak sichtbar | `output/autopilot/morning_digest.md` |
| `youtube_factory/pipeline/run.py` | Single-Video Pipeline | aktiv, produziert Runs inkl. Quarantine | `youtube_factory/pipeline/run.py` |
| `youtube_factory/pipeline/batch_run.py` | Batch-Orchestrierung | aktiv, Bandit/Style-Allocation integriert | `youtube_factory/pipeline/batch_run.py` |
| `youtube_factory/qa/engine.py` | QA + Gate-Checks | aktiv, wiederkehrende QA-Blocker | `output/autopilot/quarantine_triage.json` |
| `youtube_factory/packaging/engine.py` | Metadata/Upload-Kit/CTA | aktiv | `youtube_factory/packaging/engine.py` |
| `tools/youtube_publish_readiness.py` | publish/live readiness | aktiv (soft transcript mode verfügbar) | `output/autopilot/publish_readiness.json` |
| `tools/youtube_blindspot_audit.py` | risk aggregation / scaling decision | aktiv, derzeit `block_scale` | `output/autopilot/blindspot_audit.json` |
| `tools/youtube_control_tower_16x.py` | 16x control score | aktiv, derzeit `optimize_first` | `output/autopilot/control_tower_16x.json` |
| `tools/telegram_command_bot.py` | Telegram Command Ops | aktiv (Task vorhanden) | `docs/TELEGRAM_OPS_INTEGRATION.md`, Scheduler tasks |
| `tools/dependency_cve_scan.py` | CVE/dependency guard | aktiv, zuletzt `pass` | `output/autopilot/dependency_cve_scan.json` |

## 4) Pipelines & entrypoints (table)
| pipeline | entrypoint | typical command | output/artifact |
|---|---|---|---|
| Core Verify | `vo3lkr.ps1` | `pwsh ./vo3lkr.ps1 verify` | `output/VERIFY_SUMMARY.json` |
| Core Autopilot | `vo3lkr.ps1` | `pwsh ./vo3lkr.ps1 autopilot -Verify -Statepack` | `output/AUTOPILOT_SUMMARY.json` |
| YouTube Master | `tools/autopilot_master.ps1` | `pwsh ./tools/autopilot_master.ps1 -Mode daily` | `output/autopilot/master/<run>/summary.json` |
| One-command workflow | `tools/workflow_one_command.ps1` | `pwsh ./tools/workflow_one_command.ps1 -Mode daily -Limit 1` | digest + gate reports |
| YouTube single run | `youtube_factory.pipeline.run` | `python -m youtube_factory.pipeline.run --topic input/topic.md --style tech_authority` | `dist/<run_id>/...` |
| YouTube batch run | `youtube_factory.pipeline.batch_run` | `python -m youtube_factory.pipeline.batch_run --topics input/topics.txt --style auto --limit 3` | `youtube_factory/runs/batch_last.json` |
| Morning digest | `tools/morning_digest.ps1` | `pwsh ./tools/morning_digest.ps1` | `output/autopilot/morning_digest.md` |
| Telegram ops setup | `tools/setup_telegram_ops.ps1` | `pwsh ./tools/setup_telegram_ops.ps1` | scheduled tasks + bot state |
| Docker health | `tools/docker_health_6h.ps1` | `pwsh ./tools/docker_health_6h.ps1 -IncludeComposePs` | `output/autopilot/docker_health/*` |

## 5) Dependencies & runtime (short)
- Python: `3.13.12` (system + `.venv`)
- PowerShell: `7.5.4`
- Node: `v24.12.0`; npm: `11.7.0`
- Docker: `29.2.0`
- Python deps: `requirements.txt` (AI/ML, FastAPI/Streamlit, observability, governance, testing)
- Node deps: minimal (`@playwright/test`) in `package.json`
- Lint/type config: `pyproject.toml` (`ruff`, `mypy` baseline)

## 6) Config & env vars (names only)
### Config surfaces (files)
- `.env` (runtime config, secrets now placeholder-managed)
- `.env.secrets.local` (lokale Secrets, nicht committen)
- `output/autopilot/youtube_env.ps1` (generated runtime env script)
- `tools/autopilot_profiles.json` (mode timeouts/limits/gates)
- `docker-compose*.yml` (stack variants)
- `config/*.json`, `docs/ssot/*.yml` (policy/system baselines)

### Env var names detected (values redacted)
- `DIGISTORE24_API_KEY`, `GITHUB_TOKEN`, `Hunter_API_Key`, `OPENAI_ADMIN_KEY`, `OPENAI_API_KEY`
- `OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_SERVICE_NAME`
- `STRIPE_API_KEY`, `TELEGRAM_ALLOWED_CHAT_IDS`, `TELEGRAM_BOT_NAME`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
- `VO3LK3R_AUTH_ENABLED`, `VO3LK3R_CTA_BASE_URL`, `VO3LK3R_DASHBOARD_USER`, `VO3LK3R_DASHBOARD_PASSWORD`
- `VO3LK3R_COST_MAX_INPUT_TOKENS`, `VO3LK3R_COST_MAX_OUTPUT_TOKENS`, `VO3LK3R_COST_MAX_RETRIES`, `VO3LK3R_COST_RETRY_DELAY`
- `VO3LK3R_ENV`, `VO3LK3R_FEDERATED_REPOS`, `VO3LK3R_INBOX_DIR`, `VO3LK3R_OUTBOX_DIR`
- `VO3LK3R_LLM_CACHE_ENABLED`, `VO3LK3R_LLM_CACHE_PATH`, `VO3LK3R_LLM_CACHE_SEMANTIC`
- `VO3LK3R_MEMORY_COLLECTION`, `VO3LK3R_MEMORY_PATH`, `VO3LK3R_OLLAMA_MODEL`
- `VO3LK3R_QUANTUM_SALT`, `VO3LK3R_QUANTUM_SECRET`, `VO3LK3R_REDIS_URL`, `VO3LK3R_REPO_ROOT`
- `VO3LK3R_STATE_BACKEND`, `VO3LK3R_STATE_ENCRYPTION_ENABLED`
- `YOUTUBE_API_KEY`, `YT_API_KEY`, `VOSK_MODEL_PATH`

## 7) Known issues / TODO (bullets + file refs)
- Autopilot läuft aktuell in `fail`-Streak (zuletzt `latest_status=fail`, hohe Serienfehler). Evidenz: `output/autopilot/morning_digest.md`.
- Rollback-Guard bleibt aktiv (`rollback_required=true`, Grund `latest_run_failed`). Evidenz: `output/autopilot/rollback_guard.json`.
- Blindspot-Audit blockiert Scaling (`decision=block_scale`, `risk_score=80`). Evidenz: `output/autopilot/blindspot_audit.json`.
- Control Tower signalisiert `optimize_first` statt scale. Evidenz: `output/autopilot/control_tower_16x.json`.
- QA-only Gesamt-Tests zeigen derzeit 1 bekannten Fail in Monetization-Audit-Test (OAuth-Blocker-Erwartung). Evidenz: `tests/youtube_factory/test_monetization_audit.py`, letzter pytest-Lauf.
- Viele historische TODO/WIP-Dokumente liegen in `docs/archive/` und `docs/codex/` (teilweise nicht mehr operativ, aber vorhanden).
- Harte Gates (`publish_gate`, `runtime_budget_guard`) dominieren Top-Step-Fails. Evidenz: `output/autopilot/morning_digest.md`.

## 8) How to run / test (commands)
### Core
- `pwsh ./vo3lkr.ps1 verify`
- `pwsh ./vo3lkr.ps1 autopilot -Verify -Statepack`
- `pwsh ./vo3lkr.ps1 audit`
- `pwsh ./vo3lkr.ps1 doctor`

### YouTube Factory
- `pwsh ./tools/autopilot_master.ps1 -Mode daily`
- `pwsh ./tools/autopilot_master.ps1 -Mode batch -Limit 1`
- `pwsh ./tools/autopilot_master.ps1 -Mode qa-only`
- `pwsh ./tools/autopilot_master.ps1 -Mode recovery`
- `python -m youtube_factory.pipeline.run --topic input/topic.md --style tech_authority`
- `python -m youtube_factory.pipeline.batch_run --topics input/topics.txt --style auto --limit 3`

### Reports/Gates
- `pwsh ./tools/morning_digest.ps1`
- `python tools/youtube_publish_readiness.py --window 30 --json-out output/autopilot/publish_readiness.json`
- `python tools/youtube_live_signal_gate.py --report output/autopilot/conversion_report_live.json --json-out output/autopilot/live_signal_gate.json`
- `python tools/youtube_blindspot_audit.py --json-out output/autopilot/blindspot_audit.json`

### Tests
- `pytest -q`
- `python -m pytest tests/youtube_factory -q`
- `python -m pytest tests/youtube_factory/test_pipeline_helpers.py tests/youtube_factory/test_qa_extras.py tests/youtube_factory/test_publish_readiness.py -q`

### Node/E2E
- `npm run test:e2e`

### Docker/Ops
- `pwsh ./tools/docker_desktop_doctor.ps1 -IncludeComposePs`
- `pwsh ./tools/docker_compose_lint.ps1`
- `pwsh ./tools/docker_volume_backup.ps1 -Volume <volume> -OutDir output/autopilot/docker_backups`

## 9) Delta-ready: gaps vs monetization-ready (10-25 bullets)
- Stabiler `latest_run=ok` fehlt (Rollback bleibt aktiv).
- QA pass-rate ist zu niedrig (aktuell effektiv 0 im Digest-Fenster).
- Publish-/Live-Gates sind nicht dauerhaft gruen fuer Master-Runs.
- Blindspot blockiert Skalierung (`block_scale`).
- Control-Tower ist noch im `optimize_first`.
- Quarantine-Bestand ist hoch; Recovery-Loop noch ohne substanziellen Abbau.
- Transcript-Pfad nutzt oft `fallback_script_timing` statt stabiler echter Provider-Signale.
- Live-signal ist in Optimization-Mode oft `skipped_block_scale` statt echter Freigabe.
- Fail-Streak ist sehr hoch; root-cause-first statt mehr Volumen notwendig.
- Monetization readiness ist 80/100; Ziel fuer skalierbares Launch-Niveau eher >85.
- Stil-Diversitaet/Qualitaetskonsistenz muss steigen (Blocker in Audit).
- Runtime-/Failure-Budgets werden regelmaessig gerissen.
- A/B-Layer vorhanden, aber belastbare echte 48h-Entscheidung mit stabilen Daten fehlt noch.
- Backup/Restore ist jetzt vorbereitet, aber Restore-Drills sollten regelmaessig mit echten Test-Restores validiert werden.
- CVE-Scan ist jetzt operational, aber dauerhafte gruen-Strategie braucht laufendes Patch-Management.

## 10) Appendix: evidence pointers (paths only)
- `README.md`
- `AGENTS.md`
- `vo3lkr.ps1`
- `tools/autopilot_master.ps1`
- `tools/autopilot_profiles.json`
- `tools/morning_digest.ps1`
- `tools/workflow_one_command.ps1`
- `tools/telegram_command_bot.py`
- `tools/dependency_cve_scan.py`
- `tools/autopilot_rollback_guard.py`
- `youtube_factory/pipeline/run.py`
- `youtube_factory/pipeline/batch_run.py`
- `youtube_factory/qa/engine.py`
- `youtube_factory/packaging/engine.py`
- `output/autopilot/morning_digest.md`
- `output/autopilot/blindspot_audit.json`
- `output/autopilot/control_tower_16x.json`
- `output/autopilot/rollback_guard.json`
- `output/autopilot/master/latest.json`
- `.github/workflows/ci-quality.yml`
- `.github/workflows/ci-smoke.yml`
- `docs/youtube_factory/AUTOPILOT_MODES.md`
- `docs/TELEGRAM_OPS_INTEGRATION.md`
- `docs/policies/incident_response_playbook.md`
- `docs/policies/secrets_rotation_playbook.md`

## 11) Night-Run Addendum (2026-02-14)
- Autopilot canaries stabilized to soft-gate mode under block-scale.
- Latest successful daily summary observed: `output/autopilot/master/20260214_233944/summary.json`.
- Latest successful batch summary observed: `output/autopilot/master/20260214_232708/summary.json`.
- Current ops baseline:
  - `tools/autopilot_profiles.json` -> `daily.batch_limit=7`, `batch.batch_limit=7`
  - Telegram commands added: `/latest_daily`, `/latest_batch`, `/gate_status`
- High-volume quarantine signal remains `editing_ok` with root-cause cluster `provider_mismatch`; see `output/autopilot/quarantine_triage.json`.
