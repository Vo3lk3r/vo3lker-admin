# SHARED_STATE_CONTRACT_V1_DE.md

Status: Active  
Datum: 2026-02-28  
Scope: Phase-4 Kriterium #3

## Ziel

Shared-State-Vertrag ist explizit versioniert und validierbar.

## Contract v1

- Schema: `schemas/shared_state_v1.schema.json`
- Pflichtfelder:
  - `schema_version` (muss `1.0` sein)
  - `state_version` (integer >= 0)
  - `state` (JSON object)

## Legacy-Migration

Bestehende `shared_state.json` Dateien im alten Rohformat (nur State-Object ohne Envelope)
werden fuer die Validierung nach v1 normalisiert:

- Input: `output/shared_state.json`
- Normalized: `output/shared_state.contract.v1.json`

## Validator

```powershell
python tools/shared_state_contract_check.py `
  --input output/shared_state.json `
  --normalized-out output/shared_state.contract.v1.json `
  --report-out reports/phase4/shared_state_contract_check.json
```

Exit Codes:
- `0`: gueltig
- `10`: ungueltig
- `2`: Laufzeit-/Inputfehler
