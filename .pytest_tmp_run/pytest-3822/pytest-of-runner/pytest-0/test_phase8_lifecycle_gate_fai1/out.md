# Phase8 Eval Profile Lifecycle Gate Report

- Timestamp (UTC): `2026-03-07T03:12:50.598091+00:00`
- Today: `2026-03-01`
- Gate: `phase8_eval_profile_lifecycle`
- Valid: `False`
- Errors: `2`
- Warnings: `0`

## Stats

- Changed paths: `0`
- Profile changes: `0`
- Registry changed: `False`
- Active profiles: `0`
- Promotions: `0`
- Deprecations: `1`
- Archives: `0`

## Findings

- [error] `invalid_sunset_window`: deprecation for legacy_profile_v1 has sunset outside allowed window (-59 days)
- [error] `missing_archive_for_sunset`: deprecated profile legacy_profile_v1 exceeded sunset+grace without archive entry
