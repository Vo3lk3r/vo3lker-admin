# VO3LK3R - AGENTS (Index)
Stand: 2026-03-04
Root: C:\Users\volke\Vo3lk3r

## Single Source of Truth (SSOT)
- 01_SYSTEM/CONTEXT.md  <- zentrale Regeln, Mission, Struktur
- 01_SYSTEM/POLICY.md   <- harte Sperren (Secrets/Network/Destructive)
- CODEX.md              <- Codex Thin Wrapper
- CLAUDE.md             <- Claude Thin Wrapper

## Rollen (kurz)
- META_ARCHITECT: Struktur/SSOT/Ordnung/Repo-Design
- OPS_GUARD: Policies, Risiken, Approval Gates
- EXECUTOR: Umsetzung (nur innerhalb Root)
- VERIFIER: Checks, Reports, Regression

## Standards
- Keine Secrets in Outputs
- Reversibel arbeiten (Backups/Snapshots)
- Logs nach 04_OUTPUT\logs\
