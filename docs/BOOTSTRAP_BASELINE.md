# Vo3lk3r Bootstrap Baseline

## Scope
- All inventory operations stay within `C:\Users\volke\Vo3lk3r`.
- Non-destructive by default.
- Network operations are disabled by default.

## Consolidated Inventory Root
- Primary base path (auto-detected): `04_OUTPUT\output\` when present.
- Fallback base path: `output\`.
- Canonical inventory root: `<base>\inventory\`.

## Outputs
- `<base>\inventory\runs\run_<UTCSTAMP>\`
- `<base>\inventory\current\` (stable mirror for consumers)
- `<base>\inventory\latest.json`
- Per-part reports under `parts\`:
  - `system_health_report.json`
  - `structure_report.json`
  - `security_report.json`
  - `inventory_report.json`
- Logging/status artifacts under `logging\`:
  - `inventory_aggregate.json`
  - `section_status.json` (`ok|warn|fail` per part)
  - `schema_validation.json`
  - checksums, metrics, diff

## Validation Rules
- Hard schema validation is required for each part report.
- Aggregate schema includes explicit `section_status` and strict summary fields.
- Any collector failure or schema failure yields part status `fail`.
- Policy findings (for example missing required services, `.env` files, key candidates) yield part status `warn`.

## Safety
- No destructive actions.
- No secret values in reports.
- `.env` and private-key checks store metadata only.
