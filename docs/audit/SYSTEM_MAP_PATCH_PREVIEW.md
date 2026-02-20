# SYSTEM_MAP_PATCH_PREVIEW (Proposed SYSTEM_MAP.md)
_Last updated: 2026-02-20 16:31:02 +01:00_

## Branch
- Nicht verifizierbar: `.git` ist lokal vorhanden, aber aktuell nicht lesbar (Permission denied).

## Git Status
- Nicht verifizierbar (gleiches Zugriffsproblem).

## Recent Commits (Last 15)
- Nicht verifizierbar (gleiches Zugriffsproblem).

## Active Core (Operational)
- `src/`  (Core Runtime, Agenten, Orchestrierung)
- `tools/`  (Ops, Automationen, Guardrails)
- `docs/`  (SSOT, Evidenz, Runbooks)
- `docker/`  (Compose/Container Setup)
- `dashboard/`  (Backend + Frontend)
- `youtube_factory/`  (Content/Media Pipelines)
- `governance/`  (Manifeste und Policies)

## Output/Noise (nicht als Kernlogik behandeln)
- `output/`, `out/`, `dist/`, `exports/`, `reports/`, `backup/`, `backups/`
- Temp/Cache/venv: `.venv*`, `.pytest_*`, `.cache`, `.ruff_cache`, `.nox`, etc.

## Packs/Archive (historisch, nur referenziert nutzen)
- `Final Core/`
- `OMEGA_ABCD/`
- `VO3LK3R_*PACK*/`
- `vo3lkr_*_pack*/`

## Drift Hotspots
- `docs/evidence/manifest.json`: Referenzen auf fehlendes `SYSTEM_REPORT.md`.
- `docs/metrics/benchmarks.yml` vs `AGENTS.md`: abweichende Pass-Rate.
- `docs/archive/*`: mehrere veraltete lokale Links.

## Guardrail fuer Pflege
- Neue operative Features nur in Active Core.
- Artefakte/Exports strikt in Output/Noise.
- Packs/Archive read-only behandeln.
