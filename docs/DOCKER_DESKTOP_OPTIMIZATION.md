# Docker Desktop Optimization Pack

## Goals
- Stable 24/7 operation for orchestrator and autopilot workloads.
- Safer secret handling in Docker build/runtime paths.
- Reproducible stack profiles for dev, prod, and autopilot runs.

## Implemented
- Hardened `docker-compose.yml`:
  - healthchecks, `depends_on` conditions, `init`, restart policy
  - resource limits (`cpus`, `mem_limit`, `pids_limit`)
  - security defaults (`no-new-privileges`, `cap_drop`)
  - log rotation (`json-file`, `max-size`, `max-file`)
- Hardened `docker-compose.mcp.yml` with the same operational defaults.
- Added compose profile overlays:
  - `docker-compose.base.yml`
  - `docker-compose.dev.yml`
  - `docker-compose.prod.yml`
  - `docker-compose.autopilot.yml`
- Secret-hardening:
  - `.dockerignore` excludes `.env`, `.env.*`, key/cert files.
- Added Docker operations tooling:
  - `tools/docker_desktop_doctor.ps1`
  - `tools/docker_compose_lint.ps1`
  - `tools/docker_safe_prune.ps1`
  - `tools/docker_volume_backup.ps1`
  - `tools/docker_volume_restore.ps1`

## Run Modes
- Legacy single file:
  - `docker compose -f docker-compose.yml up -d`
- Profile-based:
  - Dev: `docker compose -f docker-compose.base.yml -f docker-compose.dev.yml --profile dev --profile ops up -d`
  - Prod: `docker compose -f docker-compose.base.yml -f docker-compose.prod.yml --profile prod up -d`
  - Autopilot: `docker compose -f docker-compose.base.yml -f docker-compose.autopilot.yml --profile autopilot up -d`

## Validation
- `pwsh ./tools/docker_compose_lint.ps1`
- `pwsh ./tools/docker_desktop_doctor.ps1 -IncludeComposePs`

## Recovery
- Backup volume:
  - `pwsh ./tools/docker_volume_backup.ps1 -Volume vo3lkr-setup-check_redis_data`
- Restore volume:
  - `pwsh ./tools/docker_volume_restore.ps1 -Volume vo3lkr-setup-check_redis_data -Archive output/docker_backups/<file>.tgz`

## Safety Notes
- Do not run `docker compose config` without `-q` in shared logs (can reveal resolved env values).
- Keep `.env` local only.
- Run `python tools/secret_incident_scan.py` before releases.
