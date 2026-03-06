# VO3LK3R Control Plane Runbook

## Purpose

This runbook is the operator-facing guide for Phase 1 control-plane actions inside `C:\Users\volke\Vo3lk3r`.

Use it when you need to:

- inspect current control-plane state
- enqueue a safe task
- dispatch one queued task
- run one bounded enqueue-and-dispatch cycle
- generate queue hygiene reports
- troubleshoot blocked or approval-required requests

## Core Files

- `01_CORE\agent_registry\data\current_registry.json`
- `01_CORE\state_engine\data\current_state.json`
- `01_CORE\command_bus\data\current_queue.json`
- `01_CORE\command_bus\data\command_history.jsonl`
- `01_CORE\command_bus\data\latest.json`
- `01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\tasks\schema\task_v2.yaml`

## Standard Safe Workflow

Recommended order:

1. refresh state
2. inspect queue
3. enqueue one safe task
4. dispatch one task
5. sync state again
6. review results

## Betriebsfreigabe

Fuer eine kanonische lokale Betriebsfreigabe auf einem normalen Windows-Host:

```powershell
pwsh -File .\run_dev_agent_release_gate.ps1
```

Optional mit sauberem Dashboard-Stop am Ende:

```powershell
pwsh -File .\run_dev_agent_release_gate.ps1 -StopDashboardAfterCheck
```

Bei restriktiver Execution Policy:

```powershell
.\run_dev_agent_release_gate.cmd
```

Der Freigabe-Lauf fuehrt in fester Reihenfolge aus:

1. Control-Center-Manifest pruefen
2. Dashboard starten
3. HTTP-Endpunkte pruefen
4. Healthcheck ausfuehren
5. Repo Guardian `preflight` ausfuehren
6. Runner Self-Test ausfuehren
7. Observability synchronisieren
8. Dev-Agent-Status aktualisieren

Auf `main`-basierten Branches ohne die aelteren Root-Level-Wrapper wird die Abdeckung reduziert, aber nicht kuenstlich blockiert:

- Manifest und Observability koennen artefaktbasiert geprueft werden
- fehlende optionale Dashboard-/HTTP-/Healthcheck-Wrapper werden im Report als `Reduced Coverage` ausgewiesen
- Pflichtchecks bleiben `repo_guardian`, `runner_self_test` und `dev_agent_status_refresh`

Ergebnisartefakte:

- `01_CORE\dev_agent\data\release_gate_latest.json`
- `01_CORE\dev_agent\data\release_gate_report.json`
- `01_CORE\dev_agent\data\release_gate_report.md`

Die Reports enthalten zusaetzlich:

- `dashboard_stopped`
- `coverage_reduced`
- `next_action`

Statusmodell:

- `PASS`: alle Pflichtschritte erfolgreich
- `WARN`: nur nicht-blockierende Warnungen, zum Beispiel Healthcheck-Warnungen oder `workspace_not_clean`
- `BLOCK`: echter Laufzeit-, Guard- oder Self-Test-Fehler

## GitHub PR Prep

Fuer die read-only GitHub-PR-Vorbereitung auf Basis des aktuellen Branch- und Gate-Zustands:

```powershell
pwsh -File .\run_github_pr_prep.ps1
```

Fuer eine explizite Draft-PR-Erstellung:

```powershell
pwsh -File .\run_github_pr_prep.ps1 -CreateDraftPr
```

Der Lauf erwartet `GITHUB_TOKEN` oder `GH_TOKEN` in Process-, User- oder Machine-Environment und schreibt:

- `01_CORE\dev_agent\data\github_pr_latest.json`
- `01_CORE\dev_agent\data\github_pr_report.md`

Read-only Default:

- Repo pruefen
- Remote-Branch pruefen
- offenen PR fuer den Branch suchen

Optionaler Schreibschritt nur mit Schalter:

- Draft-PR erstellen

## GitHub PR Status

Fuer den aktuellen Review-, Check- und Merge-Bereitschaftsstatus eines offenen PR:

```powershell
pwsh -File .\run_github_pr_status.ps1
```

Optional gezielt fuer eine PR-Nummer:

```powershell
pwsh -File .\run_github_pr_status.ps1 -PrNumber 123
```

Der Lauf erwartet `GITHUB_TOKEN` oder `GH_TOKEN` in Process-, User- oder Machine-Environment und schreibt:

- `01_CORE\dev_agent\data\github_pr_status_latest.json`
- `01_CORE\dev_agent\data\github_pr_status_report.md`

Der Statuslauf liest:

- offenen PR fuer den aktuellen Branch oder die explizite PR-Nummer
- Review-Zustaende
- Check Runs fuer den aktuellen Head-Commit
- Commit-Status

Statusmodell:

- `PASS`: keine API-Blocker, Release Gate `PASS`, keine offenen Changes-Requested oder fehlgeschlagenen Checks
- `WARN`: Draft-PR, offene Reviews, pending oder fehlgeschlagene Checks, Gate nicht `PASS`
- `BLOCK`: Token-, Repo-, PR- oder Status-API-Problem

## Command Reference

### Refresh State

```powershell
pwsh -File .\run_agent_registry.ps1
pwsh -File .\run_state_engine.ps1
```

### Inspect Command Bus Snapshot

```powershell
pwsh -File .\run_command_bus.ps1 -Command snapshot
```

Expected result:

- `status` should usually be `idle`
- `queue_depth` shows how many requests are waiting
- `last_event` shows the latest bus transition

### Enqueue One Task

```powershell
pwsh -File .\run_command_bus.ps1 -Command enqueue -Task 01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\tasks\examples\safe_write_note.yaml
```

Use this when you want queue intake without immediate execution.

### Dispatch One Queued Task

```powershell
pwsh -File .\run_command_bus.ps1 -Command dispatch-next
```

Use this when a queued task already exists and you want one bounded execution step.

### Enqueue And Dispatch In One Step

```powershell
pwsh -File .\run_command_bus.ps1 -Command enqueue-dispatch -Task 01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\tasks\examples\safe_write_note.yaml
```

Use this when you want a single bounded task run with minimal operator steps.

### Generate Queue Hygiene Report

```powershell
pwsh -File .\run_command_bus_hygiene.ps1
```

Optional non-destructive metadata backfill for legacy queue entries:

```powershell
pwsh -File .\run_command_bus_hygiene.ps1 -ApplyBackfill
```

Optional verifier normalization for transitional queue entries:

```powershell
pwsh -File .\run_command_bus_hygiene.ps1 -NormalizeVerification
```

## Recommended Safe Orchestration Pattern

For normal operator work, prefer this sequence:

```powershell
pwsh -File .\run_system.ps1 -CommandBusTask 01_CORE\vo3lkr_runner_pack_BC_telemetry_trust_v1\tasks\examples\safe_write_note.yaml -CommandBusEnqueueDispatch -SkipDailyRun
```

Why this is the recommended pattern:

- one task only
- one orchestrator cycle only
- state engine sync happens in the same bounded run
- report is written to `04_OUTPUT\output\system_reports\run_<timestamp>\`

## Result Checks

After a run, inspect:

- `01_CORE\state_engine\data\current_state.json`
- `01_CORE\command_bus\data\current_queue.json`
- `01_CORE\command_bus\data\latest.json`
- `01_CORE\observability\data\observability_summary.json`
- latest command bus hygiene report under `04_OUTPUT\output\task_logs\command_bus_hygiene\`

Healthy indicators:

- `control_plane.command_bus.status = "idle"`
- `control_plane.command_bus.queue_depth = 0`
- latest queue entry has `status = "completed"`
- latest queue entry has `verification.status = "verified"`
- `control_plane.command_bus.verification.verification_failed = 0`
- `observability.command_bus.verification.verification_failed = 0`
- `module_summary.unknown = 0`

Dashboard visibility:

- `Verified Runs` card
- `Control Plane Health` panel
- `Control Matrix -> System -> Control Plane`

In `Control Matrix -> System -> Control Plane` gilt:

- gruen bedeutet aktuell unauffaellig
- gelb zeigt Queue-Rueckstau, Approval-Bedarf, Blockierungen oder Legacy-Eintraege
- `Show Raw Detail` blendet den JSON-Block fuer genaue Ursachen ein

## Troubleshooting

### Task Is Blocked

Symptoms:

- queue entry status becomes `blocked`
- command bus latest result shows `status = "blocked"`

Typical causes:

- task path is outside `C:\Users\volke\Vo3lk3r`
- task requests network while policy denies it
- task contains destructive steps blocked by runner guard

Checks:

```powershell
pwsh -File .\run_command_bus.ps1 -Command snapshot
Get-Content .\01_CORE\command_bus\data\current_queue.json
Get-Content .\01_CORE\state_engine\data\current_state.json
```

Action:

- inspect the task YAML
- reduce risk level
- keep the task inside the workspace
- retry only after the task is made safe

### Task Requires Approval

Symptoms:

- queue entry status becomes `approval_required`

Typical causes:

- runner guard detected risky but potentially allowed actions
- Mode B needs explicit approval token flow for that task

Action:

- inspect the runner approval artifact and guard result in telemetry
- do not switch to broader execution modes just to bypass the guard
- prefer rewriting the task into smaller safe steps

### Queue Is Not Empty After Dispatch

Symptoms:

- `queue_depth` remains greater than `0`

Meaning:

- more requests are still waiting
- this is normal if multiple tasks were enqueued

Action:

- run another bounded dispatch:

```powershell
pwsh -File .\run_command_bus.ps1 -Command dispatch-next
```

### Orchestrator Shows Many Skipped Modules

This is expected when you intentionally run a bounded control-plane command such as:

```powershell
pwsh -File .\run_system.ps1 -CommandBusDispatch -SkipDailyRun -SkipHealthcheck -SkipRepoGuardian -SkipOpenAIPreflight -SkipAgentRegistry -SkipInventory -SkipObservability
```

In that case:

- `skipped` is normal
- `unknown` should still be `0`

### Legacy Queue Entries Exist

Symptoms:

- queue contains old entries without verifier fields

Action:

```powershell
pwsh -File .\run_command_bus_hygiene.ps1
```

If you want to add compatibility metadata without deleting anything:

```powershell
pwsh -File .\run_command_bus_hygiene.ps1 -ApplyBackfill
```

This only backfills missing verification metadata. It does not delete queue entries or rewrite history logs.

### Transitional Verifier Checks Exist

Symptoms:

- an older queue entry contains deprecated checks such as `summary_exists`

Action:

```powershell
pwsh -File .\run_command_bus_hygiene.ps1 -NormalizeVerification
```

This removes deprecated transitional checks and recalculates `verification.status` from the remaining checks.

## Minimal Operator Checklist

- confirm the task file is inside the workspace
- prefer example or inbox tasks before custom risky tasks
- run one bounded command-bus action at a time
- sync state after execution
- verify queue result before starting the next task
