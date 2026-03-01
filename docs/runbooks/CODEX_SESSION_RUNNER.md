# Codex Session Runner (Hybrid)

## Ziel
Startet Session-gesteuert: Stability-Preflight, Preview-Taskliste, Approval-Gate und optional Full-Poststeps.

## Quick Start
```powershell
pwsh ./tools/stability_core/run/CODEX_SESSION_RUNNER.ps1 -Mode minimal
```

Erwartet ohne Freigabe:
- ExitCode `20`
- Meldung `WAITING FOR APPROVAL: EXECUTE`

## Execute mit direktem Token
```powershell
pwsh ./tools/stability_core/run/CODEX_SESSION_RUNNER.ps1 -Mode minimal -ApprovalToken "APPROVED: EXECUTE"
```

## JSON Ausgabe (maschinenlesbar)
```powershell
pwsh ./tools/stability_core/run/CODEX_SESSION_RUNNER.ps1 -Mode minimal -Json
pwsh ./tools/stability_core/run/CODEX_SESSION_RUNNER.ps1 -Mode minimal -Json -ApprovalToken "APPROVED: EXECUTE"
```

## Execute via Approval-Datei (Polling)
```powershell
pwsh ./tools/stability_core/run/CODEX_SESSION_RUNNER.ps1 -Mode full -WaitForApproval -ApprovalFile "reports/stability_core/CODEX_APPROVAL_TOKEN.txt"
```

Inhalt der Datei:
```text
APPROVED: EXECUTE
```

## Outputs
- Preview: `reports/stability_core/TASK_LIST_PREVIEW_<timestamp>.md`
- Done: `reports/stability_core/CODEX_SESSION_RUNNER_DONE.md`

## Exitcodes
- `0` = erfolgreich
- `1` = Fehler
- `20` = waiting for approval
- `21` = approval timeout

## JSON Contract
Pflichtfelder im JSON-Output:
- `exit_code`
- `status`
- `phase`
- `mode`
- `repo_root`
- `preview_report`
- `done_report`
- `message`

| status | exit_code | phase | Trigger | done_report |
|---|---:|---|---|---|
| `waiting_approval` | 20 | `preview` | Kein Token / kein Wait-Mode | leer |
| `approval_timeout` | 21 | `preview` | Wait-Mode ohne Token bis Timeout | leer |
| `ok` | 0 | `done` | Token vorhanden oder im Wait-Mode rechtzeitig erkannt | gesetzt |
| `error` | 1 | `preflight_or_execute` | Preflight-/Runner-Fehler | leer |
