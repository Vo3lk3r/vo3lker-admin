# Runbook: Backup & Restore

## 1. Backup Procedure (Automated)
- **Scope**: `docs/`, `registers/`, `src/`, `config/`, `policies/`, `compliance/`, `revenue/`, `content/`.
- **Frequency**: Daily via GitHub Action `backup-all.yml`.
- **Local Command**: `Compress-Archive -Path . -DestinationPath "backups/VO3LK3R_BACKUP_$(Get-Date -Format 'yyyy-MM-dd').zip" -Exclude ".venv", "__pycache__"`.

## 2. Restore Procedure (Tested)
1. **Identify Version**: Select the required ZIP from `backups/` or GitHub Releases.
2. **Clear Target**: Ensure the current working directory is clean (or use a new folder).
3. **Extract**: `Expand-Archive -Path "path/to/backup.zip" -DestinationPath .`.
4. **Validation**: Run `python src/setup_check.py` to ensure integrity.

## 3. Autonomous Recovery (Phase 135)
In case of a system HALT or LOCK (e.g., triggered by Omega Interlock), the system attempts an autonomous recovery before requiring manual restore.

1. **Trigger**: System status is `HALTED`.
2. **Execution**: Run `python src/orchestration/recovery_workflow.py`.
3. **Process**:
   - **Diagnosis**: Analyzes drift metrics and violation history.
   - **Correction**: Applies autonomous patches (Phase 86).
   - **Verification**: Checks if risk probability is < 0.5.
   - **Restart**: Resumes operation if verification passes.

## 4. Data Integrity
- **Checksums**: Backup logs in `registers/audit_log.csv` should include MD5 hashes of critical SSOT files.
- **Offsite**: Ensure GitHub is the primary remote; consider a secondary cloud storage sync for `registers/`.
