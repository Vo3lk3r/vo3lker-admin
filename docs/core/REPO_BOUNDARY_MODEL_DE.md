# Repo Boundary Model (DE)

## Ziel
Klare Schreibzonen fuer einen ruhigen Governance-Betrieb mit minimalen Allowlist-Konflikten.

## Zonen
- Stable (write-protected): `governance/`, `policies/`, `config/`, `tools/`, `docs/core/`
- Runtime (allowed writes): `runtime/logs/`, `runtime/reports/`, `runtime/runs/`, `runtime/status/`
- Sandbox (drift-ignored): `sandbox/patchsets/`, `sandbox/experiments/`, `sandbox/tmp/`
- Secrets (deny publish + local): `secrets/`

## Guardian-Regeln
- `write_protected_paths` erzwingt Schutz auf Stable-Zonen.
- `write_protected_overrides` erlaubt explizite Governance-Ausnahmen (z.B. `governance/decisions.jsonl`).
- `runtime_ignore_paths` ignoriert `sandbox/` in Drift-Checks.
- `denied_globs` blockiert weiter `.env`, `secret`, `token`, `key`, `password` und `secrets/**`.

## Sandbox Fork Mode (Option A)
- Bei erkannten STABLE-Änderungen wird kein direkter STABLE-Write durchgeführt.
- Stattdessen erzeugt Guardian einen Patch-Vorschlag unter:
  - `sandbox/patchsets/YYYY-MM-DD_<CHANGE-ID>/`
  - Dateien: `proposed_changes.diff`, `rationale_DE.md`, `risk_assessment_DE.md`, `test_results_DE.md`
- Zusätzlich wird eine Review-Queue-Eintragung erstellt:
  - `runtime/runs/REVIEW_QUEUE_PATCH_PROPOSALS_DE.md`
  - Titel: `PATCH PROPOSAL <CHANGE-ID>`
  - Inhalte: Nutzen, Risiko, Tests
- STABLE darf erst nach expliziter Freigabe manuell aktualisiert werden.

## Hinweise
- Runtime- und Sandbox-Artefakte sind in `.gitignore` als lokal/temporär markiert.
- `secrets/` bleibt lokal und wird nie publiziert.
