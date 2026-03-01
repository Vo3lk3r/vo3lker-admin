# Audit Artifact Policy

## Ziel
Klare Trennung zwischen dauerhaft versionierten Audit-Dokumenten und lokalen/transienten Artefakten.

## Regeln
1. `docs/audit/*.md` ist versioniert, wenn:
   - es eine Entscheidung, einen Runbook-relevanten Ablauf oder eine reproduzierbare Betriebsanalyse dokumentiert.
2. Kurzlebige Runtime-/Scan-Ausgaben kommen nicht in Git:
   - `reports/`
   - `output/`, `out/`, `exports/`
   - temporäre Snapshots/Previews
3. Keine Secrets oder Rohdaten in Audit-Dateien.

## Standardpfade
- Versioniert:
  - `docs/audit/`
  - `docs/runbooks/`
- Lokal-only:
  - `reports/`
  - `runtime/reports/`
  - temp folders

## Durchsetzung
- `.gitignore` bleibt für volatile Artefakte strikt.
- `.git/info/exclude` darf `docs/audit/` **nicht** dauerhaft blockieren.
