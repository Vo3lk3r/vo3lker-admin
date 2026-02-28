# Revenue SAFE MODE – Befehle (DE)

## 1) Komplettlauf (empfohlen)
```powershell
pwsh -File .\tools\revenue_all_in_one.ps1 -NoMirror
pwsh -File .\tools\revenue_preparation_daily_run.ps1
```

## 2) Kernlauf (Fallback)
```powershell
pwsh -File .\tools\revenue_manual_fallback.ps1 -NoMirror
```

## 3) Tages-Bundle
```powershell
pwsh -File .\tools\revenue_daily_bundle.ps1 -NoMirror
```

## 4) Status & Diagnosen
```powershell
pwsh -File .\tools\revenue_system_status.ps1
pwsh -File .\tools\revenue_doctor.ps1
pwsh -File .\tools\revenue_preparation_doctor.ps1
pwsh -File .\tools\revenue_controlled_publish_status.ps1
pwsh -File .\tools\revenue_gate_check.ps1
pwsh -File .\tools\revenue_review_apply.ps1
```

## 5) Planung & Zusammenfassungen
```powershell
pwsh -File .\tools\revenue_weekly_review.ps1
pwsh -File .\tools\revenue_monthly_rollup.ps1
pwsh -File .\tools\revenue_morning_brief.ps1 -NoMirror
pwsh -File .\tools\revenue_evening_wrap.ps1 -NoMirror
pwsh -File .\tools\revenue_daily_status_write.ps1
pwsh -File .\tools\revenue_decision_summary_write.ps1
pwsh -File .\tools\revenue_review_queue_update.ps1 -Id RQ-003 -Status READY_FOR_REVIEW -Risk MED -NextAction "Manual Review + Claims Check" -Approval AUSSTEHEND
pwsh -File .\tools\revenue_rq1_review_prepare.ps1
pwsh -File .\tools\revenue_review_gate_decide.ps1 -Id RQ-001
pwsh -File .\tools\revenue_unblock_plan.ps1
pwsh -File .\tools\revenue_reactivate_queue_if_gates_met.ps1
pwsh -File .\tools\revenue_gate_gap_report.ps1
```

## 6) Defaults & Safety
```powershell
pwsh -File .\tools\revenue_restore_defaults.ps1
pwsh -File .\tools\revenue_restore_defaults.ps1 -DryRun
New-Item -ItemType File -Path .\REVENUE_OFF -Force
Remove-Item .\REVENUE_OFF -Force
```

## 7) Optional Task (wenn schtasks verfügbar ist)
```powershell
pwsh -File .\tools\install_revenue_allinone_schtask.ps1
pwsh -File .\tools\uninstall_revenue_allinone_schtask.ps1
```

## 8) Manueller 15-Minuten-Flow (ohne Publish)
1. Systemzustand ziehen:
```powershell
pwsh -File .\tools\revenue_system_status.ps1
pwsh -File .\tools\revenue_gate_check.ps1
```
2. Due Diligence lokal ausfuellen:
```text
docs/revenue_engine/DUE_DILIGENCE_WORKSHEET_DE.md
docs/revenue_engine/DIGISTORE24_DUE_DILIGENCE_DE.md
```
3. Review und Risiko pruefen:
```text
docs/revenue_engine/REVIEW_CHECKLIST_DE.md
docs/revenue_engine/RISK_REGISTER_DE.md
docs/revenue_engine/GO_NO_GO_UPLOAD_DE.md
docs/revenue_engine/GATE_CLOSURE_PLAN_DE.md
docs/revenue_engine/RAPID_CLOSE_PLAN_44_DE.md
```
4. Sicherheitslauf:
```powershell
.venv\Scripts\python.exe tools\gitguardian_autopilot\guardian.py scan
.venv\Scripts\python.exe tools\gitguardian_autopilot\guardian.py run-once
```
