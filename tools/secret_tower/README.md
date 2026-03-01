# Secret Tower (lokale Secrets/Key Control Tower)

## Was das Modul macht
`tools/secret_tower` liefert eine lokale, sichere Kontrollstelle für Schlüssel/Secrets:
- `scan`: scannt Repo (standardmäßig nur Repo-Root) und erstellt ein Secret-Inventar.
- `check`: prüft optional Health-Status bekannter Dienste anhand **ENV-Variablen**.
- `report`: erzeugt Markdown-Reports aus JSON-Artefakten neu.
- `export`: erstellt eine priorisierte High-Risk-Triage (`TOP50_HIGH_RISK.md` + JSON).
- `redact-test`: zeigt Maskierung + Fingerprint-Self-Check.

## Sicherheitsprinzipien
- Keine Klartext-Secrets in Reports oder Konsolen-Ausgaben.
- Funde nur als `masked` + `fingerprint_sha256`.
- Standard-Scope: nur Repo-Root.
- Zusätzliche Pfade nur explizit per `--extra`.
- Netzwerkchecks sind standardmäßig aus (`--network off`).

## CLI Nutzung
```powershell
python tools/secret_tower/run.py scan
python tools/secret_tower/run.py scan --extra "C:\Users\volke\Desktop"
python tools/secret_tower/run.py scan --include-lockfiles off --include-minified off --include-generated-artifacts off --high-risk-threshold 50
python tools/secret_tower/run.py check --network off
python tools/secret_tower/run.py check --network on
python tools/secret_tower/run.py export --top 50
python tools/secret_tower/run.py export --top 50 --include-masked on
python tools/secret_tower/run.py report
python tools/secret_tower/run.py redact-test
```

## Wichtige Scan-Optionen
- `--include-lockfiles on|off` (Standard: `off`): Lockfiles (`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`) mitscannen.
- `--include-minified on|off` (Standard: `off`): Minified/Bundle/Source-Map (`*.min.js`, `*.bundle.js`, `*.map`) mitscannen.
- `--include-generated-artifacts on|off` (Standard: `off`): generierte Artefaktpfade wie `tools/secret_tower/out`, `tools/security/secrets_audit/reports`, `.../quarantine` mitscannen.
- `--high-risk-threshold <n>` (Standard: `50`): `scan` liefert Exit-Code `2`, wenn `Hochrisiko > n`.

## Ausgabe-Artefakte
Ablage: `tools/secret_tower/out/`
- `key_inventory.json`
- `key_health.json`
- `KEY_INVENTORY.md`
- `KEY_HEALTH_REPORT.md`
- `top50_high_risk.json`
- `TOP50_HIGH_RISK.md`

## Exit-Codes
- `0`: Erfolg
- `2`: Sicherheits-Gate ausgelöst (`scan` mit Hochrisiko-Funden über Schwellwert)

## Hinweise
- `check` liest nur ENV-Variablen, keine Secret-Dateien.
- Für produktive Nutzung zuerst Rotation/Revocation, dann Bereinigung.
