# VO3LK3R – TOMs (Technische und Organisatorische Maßnahmen)

## 1. Vertraulichkeit
- **Zutrittskontrolle**: Physischer Schutz der Serverräume (Cloud-Provider Standard).
- **Zugangskontrolle**: Starke Passwörter, 2FA für alle Admin-Accounts.
- **Zugriffskontrolle**: RBAC (Role-Based Access Control) gemäß `policies/RBAC_POLICY.md`.
- **Pseudonymisierung**: Verschlüsselung sensibler Datenfelder in der DB.

## 2. Integrität
- **Weitergabekontrolle**: Verschlüsselte Übertragung (TLS/SSL).
- **Eingabekontrolle**: Lückenlose Audit-Logs via `registers/audit_log.csv`.

## 3. Verfügbarkeit & Belastbarkeit
- **Verfügbarkeitskontrolle**: Regelmäßige Backups gemäß `ops/runbook_backup_restore.md`.
- **Wiederherstellbarkeit**: Autonomous Recovery Engine (Phase 135).

## 4. Evaluierungsprozesse
- Monatliche Überprüfung der Maßnahmen via `scripts/validate_evidence.py`.
