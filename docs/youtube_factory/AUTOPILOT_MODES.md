# YouTube Factory Autopilot Modes

## Master Entrypoint
```powershell
pwsh ./tools/autopilot_master.ps1 -Mode daily
```

## Modes
- `daily`
  - `vo3lkr.ps1 verify -Smoke`
  - `youtube_factory.pipeline.batch_run`
  - `tools/youtube_quality_regression.py`
  - `tools/youtube_monetization_audit.py`
- `batch`
  - only batch content generation from topics queue
- `qa-only`
  - `pytest tests/youtube_factory -q`
  - quality regression summary generation
  - monetization readiness audit generation
- `recovery`
  - primary run
  - automatic fallback run with `--tts-provider offline_synth --no-music --style tech_authority` if primary fails

## Safety/Hardening (implemented)
- stale lock cleanup (`master.lock`) with max-age guard
- lock heartbeat with pid-aware stale detection (`master.lock` + `heartbeat.json`)
- preflight checks (venv/topics/disk)
- asset readiness + writable-path preflight
- step timeout + retry for transient failures
- step-specific timeout profiles (`step_timeouts` in `tools/autopilot_profiles.json`)
- circuit breaker on repeated failing steps
- optimization mode guard: if `blindspot_audit.decision=block_scale`, batch limit is auto-capped to `1`
- staged gate hardening: publish/live thresholds ramp over time via `tools/autopilot_profiles.json` `gates.*` config
- daily soft-fail behavior in optimization mode: `publish_gate` can be downgraded from hard-fail via `gates.publish_ready.soft_fail_when_block_scale=true`
- optional daily smoke skip in optimization mode: `verify_smoke_skip_when_block_scale=true`
- optional live signal gate skip in optimization mode: `live_signal_gate_skip_when_block_scale=true`
- canary-before-batch in daily/batch profile
- DoD artifact integrity gate (hard fail if missing required files)
- schema validation gate for `batch_last.json` + `run_manifest.json`
- retention cleanup for old `dist/` and master run folders
- atomic summary/latest JSON write
- overnight report (`output/autopilot/overnight_report.{json,md}`)
- latest pointer (`output/autopilot/master/latest.json`)
- classified exit codes (`ENV/QA_FAIL/TIMEOUT/SCHEMA_FAIL/...`)
- optional automatic recovery step when daily hard fails
- process hygiene watchdog step (`tools/autopilot_watchdog.ps1`) with optional orphan cleanup

## Supporting Autopilots
- `tools/thumbnail_experiment_autopilot.py`
  - multi-topic thumbnail A/B experiment leaderboard
- `tools/content_calendar_autopilot.py`
  - creates `output/autopilot/content_calendar.csv`
- `tools/youtube_quality_regression.py`
  - computes pass-rate, avg score, top fail reasons from recent runs
- `tools/youtube_conversion_report.py`
  - computes clicks/leads/sales/revenue readiness from events + manifests
- `tools/youtube_conversion_gate.py`
  - hard-gates conversion readiness/events/sales before scaling
- `tools/youtube_publish_readiness.py`
  - checks run-level publish gate (QA + links + CTA + chapters) and reports `publish_ready_rate` + `live_ready_rate`
- `tools/youtube_governor_output_gate.py`
  - validates deterministic 8-section `governor_output.md` contract across recent runs
- `tools/youtube_revenue_winner_pick.py`
  - picks top revenue/profit runs for scaling decisions
- `tools/youtube_profit_dashboard.py`
  - builds compact profit overview from conversion/monetization/readiness reports
- `tools/youtube_publish_gate.py`
  - enforces minimum publish-ready-rate (daily hard gate)
- `tools/tooling_audit.py`
  - audits installed free tooling and emits recommendations
- `tools/youtube_live_signal_gate.py`
  - validates minimum live conversion signal before scaling
- `tools/youtube_blindspot_audit.py`
  - fuses quality/monetization/conversion/publish/tooling signals into one prioritized blindspot action list
- `tools/youtube_gate_escalation_report.py`
  - weekly recommendation whether gate thresholds should escalate or stay in warmup mode
- `tools/youtube_gate_weekly_delta.py`
  - compares current thresholds vs previous week and writes trend decision + history snapshot
- `tools/youtube_cohort_report.py`
  - builds style/topic cohort quality report for allocation decisions
- `tools/youtube_quarantine_triage.py`
  - summarizes quarantined runs and top failed QA checks
- `tools/youtube_quarantine_recovery.py`
  - retries recoverable quarantine runs (`lufs_ok` / `caption_pacing_ok`) with safe fallback profile and archives recovered runs
- `tools/youtube_weekly_decision_report.py`
  - emits weekly `scale|optimize|hold` decision with concrete actions
- `tools/youtube_runtime_budget_guard.py`
  - enforces runtime/failure budget from latest master summary
- `tools/youtube_ffmpeg_pin.py`
  - pins resolved ffmpeg binary into env script for deterministic media runs

## Combined Operations
```powershell
# launcher wrapper (master modes)
pwsh ./tools/autopilot_launcher.ps1 -Mode MasterDaily
pwsh ./tools/autopilot_launcher.ps1 -Mode MasterBatch
pwsh ./tools/autopilot_launcher.ps1 -Mode MasterRecovery
pwsh ./tools/autopilot_launcher.ps1 -Mode MasterQaOnly
```

## Scheduler (master)
```powershell
pwsh ./tools/autopilot_scheduler.ps1 -Frequency MasterDaily -Time 02:00
pwsh ./tools/autopilot_scheduler.ps1 -Frequency MasterQaOnly -Time 06:00
pwsh ./tools/autopilot_scheduler.ps1 -DryRun -Frequency MasterDaily -Time 02:00
```

## Morning Digest
```powershell
pwsh ./tools/morning_digest.ps1
```
Includes quality + monetization + conversion summary.
Includes process hygiene (`stale_lock`, orphan process count, cleanup actions).

## Operating Model
- Role/Skill/Capability SSOT:
  - `docs/youtube_factory/ROLE_SKILL_MATRIX.md`

## Sleep-Safe One-Command
```powershell
pwsh ./tools/autopilot_sleep_safe.ps1 -Limit 1
```
- Flow: `qa-only` gate -> soft `verify -Smoke` (warn-only) -> productive `batch` run -> morning digest.
- Goal: overnight output should continue even when smoke verify is flaky.

## OAuth Setup Helper
```powershell
pwsh ./tools/setup_youtube_oauth.ps1 `
  -ClientJsonPath "input/secrets/youtube_client.json" `
  -RefreshToken "<refresh_token>" `
  -CtaBaseUrl "https://yourdomain.com"
```
- Generates: `output/autopilot/youtube_env.ps1`
- `autopilot_sleep_safe.ps1` auto-loads this file when present.

## Refresh Token Helper
```powershell
# 1) Generate login URL
.\.venv\Scripts\python.exe tools/youtube_oauth_refresh_token.py `
  --client-json output/autopilot/youtube_client.local.json

# 2) After Google login, rerun with auth code from callback URL
.\.venv\Scripts\python.exe tools/youtube_oauth_refresh_token.py `
  --client-json output/autopilot/youtube_client.local.json `
  --auth-code "<paste_auth_code_here>"
```
- Writes token file: `output/autopilot/youtube_refresh_token.local.txt`
- Updates env file: `output/autopilot/youtube_env.ps1`

## One-Click OAuth (Recommended)
```powershell
.\.venv\Scripts\python.exe tools/youtube_oauth_oneclick.py `
  --client-json output/autopilot/youtube_client.local.json `
  --cta-base-url "https://yourdomain.com"
```
- Opens browser automatically.
- Captures OAuth callback locally.
- Writes `YOUTUBE_REFRESH_TOKEN` directly to `output/autopilot/youtube_env.ps1`.

## State Files
- `output/autopilot/master_runs.jsonl`
- `output/autopilot/master/<run_id>/summary.json`
- `output/autopilot/quality_regression.json`
- `output/autopilot/conversion_report.json`
- `output/autopilot/conversion_gate.json`
- `output/autopilot/conversion_gate.md`
- `output/autopilot/conversion_events.jsonl`
- `output/autopilot/publish_readiness.json`
- `output/autopilot/governor_output_gate.json`
- `output/autopilot/revenue_winner_pick.json`
- `output/autopilot/profit_dashboard.json`
- `output/autopilot/tooling_audit.json`
- `output/autopilot/blindspot_audit.json`
- `output/autopilot/gate_escalation_report.json`
- `output/autopilot/gate_weekly_delta.json`
- `output/autopilot/gate_escalation_history.jsonl`
- `output/autopilot/cohort_report.json`
- `output/autopilot/quarantine_triage.json`
- `output/autopilot/quarantine_recovery.json`
- `output/autopilot/quarantine_recovery.md`
- `output/autopilot/weekly_decision_report.json`
- `output/autopilot/runtime_budget_guard.json`
- `output/autopilot/process_hygiene.json`
- `output/autopilot/process_hygiene.md`
- `output/autopilot/content_calendar.csv`
- `output/autopilot/thumbnail_experiment.json`

## Staged Gate Hardening
- Config path: `tools/autopilot_profiles.json` under `daily|batch|qa-only -> gates`
- `publish_ready` gate ramps weekly from warmup base toward stricter target.
- `live_ready` gate ramps bi-weekly and stays soft in optimization mode (`warmup_when_block_scale`).
- Effective thresholds are written in each master `summary.json` under `gate_thresholds`.

## Runtime Window (Configured)
- `command runtime`: 600 minutes (`timeout_seconds = 36000`) for `daily`, `batch`, `qa-only`, `recovery`.
- `batch action window`: 300 minutes (`step_timeouts.youtube_batch = 18000`) for `daily` + `batch`.

## Conversion Event Logging
```powershell
.\.venv\Scripts\python.exe tools/youtube_conversion_event.py --run-id 20260212_160705 --event click --source description --tier live
.\.venv\Scripts\python.exe tools/youtube_conversion_event.py --run-id 20260212_160705 --event lead --source description --tier live
.\.venv\Scripts\python.exe tools/youtube_conversion_event.py --run-id 20260212_160705 --event sale --value 49 --source description --tier live
```
Prefer validated helper for live events:
```powershell
.\.venv\Scripts\python.exe tools/youtube_live_event_capture.py --run-id 20260212_164222 --event click --source description
```

## CSV Event Import
```powershell
.\.venv\Scripts\python.exe tools/youtube_event_import_csv.py --csv input/conversion_events.csv
```

## Data-Tiering
- Event field: `data_quality_tier` with values `live|imported|synthetic`
- `youtube_revenue_winner_pick.py` defaults to `--tier-filter live`
- `youtube_conversion_report.py` supports `--tier-filter all|live|imported|synthetic`
- Autopilot now generates both:
  - `conversion_report.json` (`all`)
  - `conversion_report_live.json` (`live`)

## Monetization Env Vars
- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN`
- `VO3LK3R_CTA_BASE_URL` (example: `https://yourdomain.com`)
- `VO3LK3R_CTA_DEFAULT_PATH` (optional, default: `/offer`)
