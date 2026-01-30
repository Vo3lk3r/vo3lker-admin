# Changelog

## [2026-01-28] - System Harmonization & Taskpack Scan
### Added
- Created `registers/`, `policies/`, `compliance/`, `revenue/`, `content/` directories per Taskpack 1.1.
- Initialized `registers/audit_log.csv` and `registers/risk_register.md`.
- Integrated `VO3LK3R_TASKPACK_2026-01-28` into system planning.
- Created `compliance/templates/` with `IMPRESSUM.md`, `DSGVO.md`, and `AFFILIATE_DISCLOSURE.md`.
- Initialized `revenue/offer_catalog.yml` for monetization tracking.
- Added `ops/runbook_start_stop.md` and `ops/runbook_backup_restore.md` for system stability.
- Created `revenue/kpi_schema.yml` for tracking and analytics.
- Initialized `content/asset_registry.csv` for content compliance.
- Developed `reports/monthly_report_gen.py` for automated authority reporting.
- Created `scripts/export_evidence.ps1` for cryptographically linked evidence exports.
- Hardened `.github/workflows/ci-quality.yml` with SSOT and Link Integrity gates.

### Changed
- Moved security and compliance policies from `docs/` to respective specialized folders.
- Standardized relative links in all core documents (G2 compliance).
