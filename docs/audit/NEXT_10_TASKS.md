# NEXT_10_TASKS (PREVIEW, priorisiert)
Stand: 2026-02-20 16:31:02 +01:00

## Decision: Stability vs Expansion
**Entscheidung: Stability first (80/20)**
- Begruendung: Kern-Drift und Observability-Uneinheitlichkeit blockieren verlaessliche Expansion.

## Top 10
1. Git-Zugriff auf `.git` sauber herstellen (read access), danach Branch/Status/Commit-Historie neu erfassen.
2. `docs/evidence/manifest.json` fehlende `SYSTEM_REPORT.md`-Pfade korrigieren oder Datei wiederherstellen.
3. Single-Source fuer KPI definieren: `docs/metrics/benchmarks.yml` gegen `AGENTS.md` harmonisieren (Pass-Rate-Konflikt 46.4 vs 99.1).
4. Schnellfix fuer tote Doku-Links (`docs/archive/**`) mit Fokus auf haeufig referenzierte Dateien.
5. `SYSTEM_MAP.md` auf „Active Core vs Output/Archive“ entschlacken (Preview liegt vor).
6. Noise-Isolation: klare Pfadrichtlinien fuer `output/`, `dist/`, `exports/`, `backups/` dokumentieren.
7. Minimal-Health-Check Script erstellen/aktivieren: Manifest-Pfade + Benchmarks-Konsistenz + Link-Check.
8. Dashboard/Tools-Dateidichte evaluieren (52305/9798): prune/ignore-Strategie fuer schnellere Scans.
9. Invoices-Fluss dokumentieren (`01_SYSTEM/registers/invoices.csv` + `src/invoice_build.py`) als kontrollierter Output-Pfad.
10. Danach Expansion-Fenster oeffnen: nur 1-2 neue Features, gekoppelt an stabile Checks.
