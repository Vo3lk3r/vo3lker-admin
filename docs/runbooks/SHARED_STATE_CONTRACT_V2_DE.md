# SHARED_STATE_CONTRACT_V2_DE.md

Status: Active  
Datum: 2026-03-01  
Scope: Phase-6 P6-04

## Ziel

- Shared-State-Vertrag um Konfliktaufloesung erweitern und validatorisch absichern.

## Contract v2

- Schema: `schemas/shared_state_v2.schema.json`
- Pflichtfelder:
  - `schema_version` (muss `2.0` sein)
  - `state_version` (integer >= 0)
  - `state` (JSON object)
  - `conflict_resolution` (object)

## Konfliktregeln

- Policy: `last_writer_wins`
- `conflict_resolution.conflicts`: Liste dokumentierter Konfliktfaelle
- `conflict_resolution.resolved_count`: muss `len(conflicts)` entsprechen
- Pro Konflikt:
  - `key`
  - `winner`
  - `loser`
  - `reason`
  - `resolved_at_utc`

## Validator

```powershell
python tools/phase6_shared_state_conflict_v2_check.py `
  --input docs/runbooks/PHASE6_SHARED_STATE_V2_SAMPLE_2026-03-01.json `
  --normalized-out docs/runbooks/PHASE6_SHARED_STATE_V2_NORMALIZED_2026-03-01.json `
  --report-out docs/runbooks/PHASE6_SHARED_STATE_V2_CHECK_REPORT_2026-03-01.json
```

Exit Codes:
- `0`: gueltig
- `10`: ungueltig
- `2`: Laufzeit-/Inputfehler
