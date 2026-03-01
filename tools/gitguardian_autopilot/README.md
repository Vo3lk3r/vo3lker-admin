# GitGuardian Autopilot (Lokal)

## Was das Tool macht
- Erkennt lokale Änderungen im Repository.
- Staged nur Dateien innerhalb einer expliziten Allowlist.
- Blockiert Commit/Push bei Secret-Hinweisen, Deny-Glob-Treffern, zu großen Dateien oder Pfaden außerhalb der Allowlist.
- Führt Sicherheits-Gates aus (`pytest`, optional `ruff`, `compileall`).
- Schreibt Audit-Log, Tagesstatus und Tagesreport auf Deutsch.

## Aktivierung des Autopiloten
1. Datei `tools/gitguardian_autopilot/config.yml` öffnen.
2. `autopilot_on: true` setzen.
3. Optional: Intervall, Checks und Limits anpassen.

Wichtig: Standard ist absichtlich `autopilot_on: false`.

## Panic Button
Wenn die Datei `AUTOPILOT_OFF` im Repo-Root existiert, stoppt `run-once` sofort ohne Commit/Push.

## Typische Gründe, warum GitHub "inaktiv" wirkt
- `autopilot_on` ist `false`.
- Datei `AUTOPILOT_OFF` ist vorhanden.
- Secret Scan hat Treffer erkannt.
- Dateien sind außerhalb der Allowlist.
- Denied-Glob hat angeschlagen.
- Tests/Checks sind fehlgeschlagen.
- Lock-Datei verhindert parallelen Lauf.

## Sicherheitsgarantien
- Kein `git add .`
- Kein Force-Push
- Kein Rebase, kein Reset-Hard, kein History-Rewrite
- Re-Scan nach Staging vor Commit
- Detaillierte deutsche Logs unter `logs/gitguardian_autopilot/`

## Repo Boundary Model (Zonen)
- Stable (write-protected): `governance/`, `policies/`, `config/`, `tools/`, `docs/core/`
- Runtime (allowed writes): `runtime/logs/`, `runtime/reports/`, `runtime/runs/`, `runtime/status/`
- Sandbox (drift-ignored): `sandbox/patchsets/`, `sandbox/experiments/`, `sandbox/tmp/`
- Secrets (deny publish): `secrets/` sowie `.env`/`token`/`secret`-Muster per Deny-Globs

### Sandbox Fork Mode
- STABLE-Änderungen werden nicht direkt gestaged/committed.
- Guardian erzeugt stattdessen einen Proposal-Fork in `sandbox/patchsets/YYYY-MM-DD_<CHANGE-ID>/`.
- Pflichtartefakte: `proposed_changes.diff`, `rationale_DE.md`, `risk_assessment_DE.md`, `test_results_DE.md`.
- Review-Queue-Eintrag wird unter `runtime/runs/REVIEW_QUEUE_PATCH_PROPOSALS_DE.md` ergänzt.
- STABLE-Übernahme erst nach expliziter Freigabe.

## Schnellstart
```powershell
# Status
powershell -File tools/gitguardian_autopilot/ps/gitguardian.ps1 -Command status

# Sicherheitsprüfung
powershell -File tools/gitguardian_autopilot/ps/gitguardian.ps1 -Command scan

# Ein Lauf
powershell -File tools/gitguardian_autopilot/ps/gitguardian.ps1 -Command run-once
```

Nächste Schritte: `doctor` ausführen und danach geplante Task installieren.
