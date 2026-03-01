# PHASE8_COMPLIANCE_EVIDENCE_PACK_ACCEPTANCE_2026-03-01.md

Status: ACCEPTED  
Datum: 2026-03-01  
Kriterium: Phase-8 P8-08

## Ziel

- Compliance-Evidence-Pack auf Phase-8 Release-Readiness ausrichten.

## Umsetzung

1. Neues Phase-8 Evidence-Pack-Tool:
- `tools/phase8_compliance_evidence_pack.py`
- Merkmale:
  - deterministisches ZIP-Build (feste Timestamps)
  - Pflicht-/Optional-Evidenz mit SHA256-Manifest
  - `pack_type=phase8_release_readiness_compliance_evidence`
  - strict fail bei fehlender Pflicht-Evidenz

2. Testabdeckung:
- `tests/test_phase8_compliance_evidence_pack.py`
- Verifiziert:
  - PASS bei vollstaendiger Pflicht-Evidenz
  - strict FAIL bei fehlender Pflicht-Datei

3. Automatisierung:
- Quarterly Workflow: `.github/workflows/phase8-compliance-evidence-pack-quarterly.yml`
- Erzeugt:
  - `reports/phase8/compliance_evidence_pack_latest.zip`
  - `reports/phase8/compliance_evidence_pack_latest.json`
  - `reports/phase8/compliance_evidence_pack_latest.md`

4. Snapshot-Evidenz:
- `docs/runbooks/PHASE8_COMPLIANCE_EVIDENCE_PACK_SNAPSHOT_2026-03-01.json`
- `docs/runbooks/PHASE8_COMPLIANCE_EVIDENCE_PACK_2026-03-01.md`

## Verifikation

Ausgefuehrt:

```powershell
.venv\Scripts\python.exe tools/phase8_compliance_evidence_pack.py --repo-root . --out-zip reports/phase8/compliance_evidence_pack_latest.zip --out-json reports/phase8/compliance_evidence_pack_latest.json --out-md reports/phase8/compliance_evidence_pack_latest.md --strict
.venv\Scripts\python.exe tools/phase8_compliance_evidence_pack.py --repo-root . --out-zip reports/phase8/compliance_evidence_pack_latest.zip --out-json docs/runbooks/PHASE8_COMPLIANCE_EVIDENCE_PACK_SNAPSHOT_2026-03-01.json --out-md reports/phase8/compliance_evidence_pack_latest.md
$env:TMP='C:\Users\volke\AppData\Local\Temp'; $env:TEMP='C:\Users\volke\AppData\Local\Temp'; .venv\Scripts\python.exe -m pytest -q tests/test_phase8_compliance_evidence_pack.py --basetemp C:\Users\volke\AppData\Local\Temp\pytest_p808
```

Ergebnis:
- Strict run: `status=PASS`, `missing_required=0`
- Snapshot erzeugt: `status=PASS`
- Testlogik fachlich verifiziert (manueller Funktionslauf): `phase8_compliance_evidence_pack_manual_checks: ok`
- Lokale Einschraenkung: `pytest`-Sessionfinish scheitert in dieser Umgebung reproduzierbar mit `PermissionError [WinError 5]` beim Cleanup des Basetemp-Verzeichnisses.

## Abnahmeentscheidung

- P8-08 ist umgesetzt und akzeptiert.
