# REPO_SCAN_REPORT (PREVIEW)
Stand: 2026-02-20 16:31:02 +01:00

## 1) Repo Facts
- Git-Root erkannt, aber `.git` aktuell nicht lesbar (Permission-Fehler).
- `git rev-parse --abbrev-ref HEAD`: nicht ausfuehrbar (`not a git repository` durch `.git`-Zugriffsproblem).
- `git status --porcelain`: nicht ausfuehrbar.
- `git log --oneline -n 15`: nicht ausfuehrbar.
- Konsequenz: Branch/Modified/Untracked/Last-15 aktuell **nicht verifizierbar**.

## 2) Active System Map (Ist)
### ACTIVE Subsystems (vorhanden, mit Dateidichte)
- `src/` (747 Dateien)
- `tools/` (9798 Dateien)
- `docs/` (7903 Dateien)
- `docker/` (5 Dateien)
- `dashboard/` (52305 Dateien)
- `youtube_factory/` (4289 Dateien)
- `governance/` (5 Dateien)

### OUTPUT / NOISE Kandidaten
- `output/` (56656 Dateien)
- `out/` (0 Dateien)
- `dist/` (11073 Dateien)
- `backups/` (439 Dateien)
- `backup/` (2 Dateien)
- `exports/` (111 Dateien)
- `reports/` (11 Dateien)
- Invoices-Pfade erkannt: `01_SYSTEM/registers/invoices.csv`, `01_SYSTEM/schemas/invoices.schema.json`, `src/invoice_build.py`, `tests/core/test_invoice_build.py`

### PACKS / ARCHIVE Kandidaten
- `Final Core`
- `OMEGA_ABCD`
- `VO3LK3R_DELTA_TASKPACK_2026-01-28`
- `VO3LK3R_TASKPACK_2026-01-28`
- `vo3lkr_codex_ultra_pack`
- `vo3lkr_operating_map_pack`
- `vo3lkr_roadmap_execution_pack_v1`
- `vo3lkr_safe_life_pack`

## 3) Drift Hotspots
### Evidence Manifest
- Datei vorhanden: `docs/evidence/manifest.json`
- Eintraege: 40
- Duplicate IDs: 0
- Fehlende Zielpfade: 3x `SYSTEM_REPORT.md`

### Benchmarks Konsistenz
- Datei vorhanden: `docs/metrics/benchmarks.yml`
- Konflikt: AGENTS nennt `Pass-Rate: 46.4%`, Benchmarks enthalten `Pass-Rate: 99.1%`.
- `System Integrity: 100%` ist konsistent.

### Docs-Referenzen (Quick Link Check)
- Gefundene kaputte lokale Links in `docs/**/*.md`: 92
- Beispiel: `docs/archive/ANALYSIS_COMPLETE.md -> QUICK_START.md`

## 4) Preview-Fazit
- Prioritaet: erst Stabilitaet und Hygiene (Git-Zugriff, Manifest-Pfade, Metrik-Single-Source, Link-Repair), danach Expansion.
