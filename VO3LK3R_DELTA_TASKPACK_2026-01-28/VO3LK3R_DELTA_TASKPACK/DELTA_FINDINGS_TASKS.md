# VO3LK3R – Delta Findings & Tasks (From Uploaded Files) – 2026-01-28

## Sources
- SYSTEM_REPORT.md
- vo3lkr.179492.log
- recovery_engine.py
- kpi_schema.yml
- offer_catalog.yml
- revenue_log.csv

---

## 1) Critical Findings (P0)
### F1 — Production claims not supported by runtime evidence
- Setup check ran with `env=dev` and explicitly **skipped production security check**.
- `VO3LKR_RUN_ID` missing → run_id shows `unknown`, weak auditability.

**Tasks**
- Enforce `VO3LKR_RUN_ID` required in PROD; generate if missing in DEV and persist.
- Add `ENV=prod` gate in CI and a separate “prod security check” workflow.

### F2 — Duplicate log lines / handler duplication
- Log entries appear duplicated; handler list contains duplicate RotatingFileHandler.

**Tasks**
- Fix logger handler registration (dedupe handlers) to prevent doubled evidence/events.
- Add log schema version + correlation id.

### F3 — Revenue taxonomy mismatch + sample data is “free”
- `kpi_schema.yml` defines `utm_source` list without `direct`, and `utm_medium` without `none`.
- `revenue_log.csv` uses `direct/none`, so validator would fail.
- Revenue entries are 0 EUR (likely “Free System Audit”) → KPI “Total Revenue” becomes misleading unless freebies are separated.

**Tasks**
- Add allowed values or normalize (`direct`/`none`) in taxonomy.
- Split revenue KPIs: `GrossRevenuePaid`, `FreeConversions`, `AOVPaid`, etc.
- Add ingestion validator that rejects unknown taxonomy OR maps to canonical values.

### F4 — Evidence linkage needs enforcement
- revenue_log.csv uses Evidence_Link `EVID-007` → must exist in manifest.json and be referenced by offer/phase/capability.

**Tasks**
- Add evidence validator: every Evidence_Link must exist in `docs/evidence/manifest.json`.
- Auto-append missing evidence entries as TODO stubs (not fabricated).

### F5 — Recovery Engine is entry-point only
- `recovery_engine.py` runs recovery sequence via `get_recovery_workflow(mock_orchestrator)`; production orchestrator integration not proven.

**Tasks**
- Add CLI flags: `--run-id`, `--env`, `--reason`, `--max-attempts`.
- Integrate real orchestrator + Omega Interlock reason codes.
- Add tests: success/failure paths, exit codes, evidence capture.

---

## 2) Concrete P0 Task List (Actionable)
1. **Run ID**: Generate+export `VO3LKR_RUN_ID` and store in audit log.
2. **Logger Dedupe**: Prevent duplicate handlers; verify one line → one event.
3. **Prod Security Gate**: Make prod checks mandatory in CI for release.
4. **Revenue Taxonomy Fix**: Align `kpi_schema.yml` with observed `revenue_log.csv` OR normalize inputs.
5. **Paid vs Free**: Separate KPIs and offer types; ensure revenue KPIs reflect paid income.
6. **Evidence Validator**: Enforce EVID existence; link offers/transactions → evidence.
7. **Recovery Engine Hardening**: CLI args + real orchestrator + tests + evidence pack entries.
8. **Benchmarks Hook**: Link latency thresholds used in logs to `benchmarks.yml` (single source).

---

## 3) Outputs to generate next (recommended artifacts)
- `scripts/validate_revenue_log.py` (taxonomy + evidence checks)
- `scripts/validate_logs.py` (duplicate detection + schema)
- `ops/run_id_policy.md` (DEV vs PROD rules)
- `ops/recovery_runbook.md` (how to respond to Omega Interlock)
