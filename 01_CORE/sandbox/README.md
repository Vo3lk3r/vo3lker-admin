# VO3LK3R Soft Sandbox (Windows)

## Was ist das?
Der Soft Sandbox Layer erzwingt sichere Ausfuehrung fuer Runner/Codex-Aufgaben innerhalb von `C:\Users\volke\Vo3lk3r`.

Ziele:
- Default `DENY` fuer riskante Befehle.
- Pfadschutz: nur innerhalb des erlaubten Workspace-Roots.
- Netzwerk standardmaessig deaktiviert.
- Destruktive Aktionen standardmaessig deaktiviert.
- Nachvollziehbarkeit ueber `01_CORE\monitoring\logs\sandbox.log`.

## Komponenten
- `sandbox_policy.json`: Regeln (Root, Blocklisten, Netzwerk/Destruktiv-Gates).
- `sandbox_guard.ps1`: Validierung von Command, Pfaden, Tokens.
- `sandbox_exec.ps1`: Sichere Ausfuehrung mit Logging (allow/deny + Grund + Exit-Code).
- `sandbox_smoketests.ps1`: Sicherheits- und Positivtests.

## Smoketests ausfuehren
```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\sandbox\sandbox_smoketests.ps1
```

Erwartung:
- Mindestens 10 DENY-Testfaelle und 5 ALLOW-Testfaelle.
- Keine echten destruktiven Aktionen; Tests laufen ueber Validierung/Dry-Run.
- Ausgabe mit Summenzeile (passed/failed) und Exit-Code `0` bei Erfolg.

## Befehle ueber sandbox_exec.ps1 ausfuehren
Basisbeispiel:
```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\sandbox\sandbox_exec.ps1 `
  -Command "Get-ChildItem" `
  -Args @(".\\01_CORE") `
  -Cwd "C:\Users\volke\Vo3lk3r" `
  -TaskId "task_001"
```

Nur Validierung (kein echter Start):
```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\01_CORE\sandbox\sandbox_exec.ps1 `
  -Command "Remove-Item" `
  -Args @("C:\\Windows\\Temp\\x.txt") `
  -Cwd "C:\Users\volke\Vo3lk3r" `
  -TaskId "task_dryrun" `
  -DryRun
```

## Tokens
- `NETWORK_OK:<task_id>`
  Aktiviert Netzwerkzugriff nur fuer die passende Task-ID.
- `APPROVE_DESTRUCTIVE_STEP`
  Erforderlich fuer destruktive Kommandos, zusaetzlich nur falls Command+Pfad in der Policy-Allowlist sind.

Hinweis:
- Ohne gueltige Tokens bleibt Verhalten `DENY`.
- Alle Entscheidungen werden in `sandbox.log` protokolliert.
