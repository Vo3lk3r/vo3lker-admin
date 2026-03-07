# Phase6 Eval Profile Impact Report

- Timestamp (UTC): `2026-03-07T01:08:42.579509+00:00`
- Base Ref: `None`
- Changed Files: `1`
- Profiles Checked: `1`
- Valid: `False`

## Errors

- eval/profiles/release_readiness_v1.json: version bump required for changed profile (old=1, new=1)

## Profile Impacts

- `eval/profiles/release_readiness_v1.json` -> `release_readiness_v1`
  versions: previous=1 current=1 bumped=False
  evaluators: +['semantic_quality'] -[]
  required_status: +['semantic_quality'] -[] ~[]
