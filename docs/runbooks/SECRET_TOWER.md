# Runbook: SECRET_TOWER

## Zweck
Dieses Runbook beschreibt die sichere Nutzung des lokalen Secret-Tower-Moduls.

## Schnellstart
```powershell
python tools/secret_tower/run.py scan --include-lockfiles off --include-minified off --include-generated-artifacts off --high-risk-threshold 50
python tools/secret_tower/run.py check --network off
python tools/secret_tower/run.py export --top 50
python tools/secret_tower/run.py report
```

## Scan-Scope
- Standard: nur Repo-Root.
- Zusätzliche Pfade nur explizit:
```powershell
python tools/secret_tower/run.py scan --extra "C:\Users\volke\Desktop"
```
- Standardmäßig werden Lockfiles, Minified-Dateien und generierte Artefakte nicht gescannt.
- Diese können bewusst aktiviert werden:
```powershell
python tools/secret_tower/run.py scan --include-lockfiles on --include-minified on --include-generated-artifacts on
```

## Wenn Funde auftreten
1. Secret sofort beim Anbieter sperren/rotieren.
2. Neue Zugangsdaten erzeugen.
3. Alte Werte als kompromittiert behandeln.
4. Code/Dateien bereinigen.
5. Scan erneut ausführen, bis Hochrisiko-Funde im Zielbereich akzeptabel sind.

## Rotation-Checkliste
- [ ] Betroffene Dienste identifiziert
- [ ] Keys/Tokens rotiert oder widerrufen
- [ ] Lokale Konfiguration aktualisiert (nur Key-Namen, keine Klartexte im Repo)
- [ ] Logs/Reports auf Klartext geprüft
- [ ] `scan` erneut ausgeführt
- [ ] `check --network off` (oder bewusst `--network on`) dokumentiert

## Safety Gates
- Keine Klartext-Secrets in Markdown/JSON/Konsole.
- Nur `masked` + `fingerprint_sha256` speichern.
- Netzwerkchecks nur mit `--network on`.
- Exit-Code `2`, wenn Hochrisiko-Funde über dem Schwellwert liegen (`--high-risk-threshold`).

## Triage-Export (High-Risk)
- Für schnelle Abarbeitung:
```powershell
python tools/secret_tower/run.py export --top 50
```
- Der Export enthält standardmäßig **keine** Masked-Werte.
- Nur bei Bedarf:
```powershell
python tools/secret_tower/run.py export --top 50 --include-masked on
```

## Wichtige Dateien
- `tools/secret_tower/run.py`
- `tools/secret_tower/src/scanner.py`
- `tools/secret_tower/src/healthchecks.py`
- `tools/secret_tower/out/KEY_INVENTORY.md`
- `tools/secret_tower/out/KEY_HEALTH_REPORT.md`
