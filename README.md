# Vo3lk3r - Admin & Automations

**Workflows**
- ![Backup](https://github.com/Vo3lk3r/Vo3lk3r-admin/actions/workflows/backup-all.yml/badge.svg) [Backup All Repos](../../actions/workflows/backup-all.yml)
- ![Audit](https://github.com/Vo3lk3r/Vo3lk3r-admin/actions/workflows/audit.yml/badge.svg) [Repo Audit](../../actions/workflows/audit.yml)
- ![Combined](https://github.com/Vo3lk3r/Vo3lk3r-admin/actions/workflows/backup-and-audit.yml/badge.svg) [Backup -> Audit](../../actions/workflows/backup-and-audit.yml)

**Was passiert**
- **Backup**: Alle Repos spiegeln, komprimieren, als Artefakte ablegen.
- **Audit**: Alle Repos + Rechte auflisten (`audit.json` als Artefakt).
- **Combined**: Startet Backup, dann Audit.

**Läufe**
- Zuletzt gelaufene Jobs: siehe **Actions** -> jeweiliger Workflow.
- Artefakte: im jeweiligen Run unter **Artifacts** (z. B. `github-backups`, `repo-audit`).

