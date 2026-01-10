# Meta Governor – Konzept & Guardrails

## Zielbild
Ein sicherer Controller, der Evaluation/Nightly-Trends beobachtet und kontrollierte, nachvollziehbare Aktionen vorschlägt/ausführt.

- **Sensing**: liest `evaluation_summary.json` + Trend-Issue/Trend-Dataset
- **Reasoning**: erkennt Regressionen/Spikes/Drift (Pass-Rate, Fail-Count, Mode, Dataset-Type)
- **Acting**: nur Allowlist (Issue-Kommentare, Labels, Issue-Create/Update)
- **Auditing**: JSONL-Audit jedes Entscheids (`out/governor/governor_audit.jsonl`)

## Sicherheitsregeln (nicht verhandelbar)
- Kein Auto-Merge, keine Branch-Protection-Änderungen
- Kein Write in Repo (keine Commits); nur API-Aktionen via `GITHUB_TOKEN`
- Minimal-Permissions: `issues:write`, kein `contents:write`
- Allowlist: Issue erstellen/aktualisieren, Labels setzen, Kommentar posten
- **Dry-Run standard**: report-only; `ISSUES_WRITE=1` schaltet kontrolliert Issues-Update frei

## Roadmap (3 Stufen)
1. **Observer** (Stage 1)
   - Output: Trend-Issue kommentieren/aktualisieren + kompakte "Governor Summary"
   - Inputs: `output/evaluation_summary.json` oder `eval/results/evaluation_summary.json`, optional `docs/metrics-dashboard/data/trend.json`
   - Actions: Issue-Update mit Top-Fail-Gründen + KPI; ALERT/SPIKE Marker
   - Audit: `governor_audit.jsonl` als Workflow-Artefakt

2. **Ticket-Automation** (Stage 2)
   - Trigger: `drop_pp > 5` oder `fail_spike == true`
   - Dedup-Key: `<dataset_type>|<semantic_mode>|<top_reason>`
   - Action: "Regression: <Reason>" Issue erstellen/aktualisieren

3. **PR-Policy Guidance** (Stage 3) ✨
   - Output: "Merge-Readiness" Kommentar auf PR mit KPI-Kontext
   - Inputs: `evaluation_summary.json` + Trend-Dataset + PR-Context (GitHub)
   - Actions: Kommentar posten mit Trend-Vergleich + Empfehlungen
   - Audit: `pr_guidance_audit.jsonl` als Workflow-Artefakt
   - Sicherheit: Keine Auto-Anpassung, kein Auto-Merge; Governance-PRs nur mit manueller Freigabe

## Workflow & Nutzung
- Workflow: `.github/workflows/meta-governor.yml` (02:15 UTC, `workflow_dispatch`)
- Standardlauf: **dry-run**; artefakte werden hochgeladen
- **Workflow Dispatch Inputs (guarded)**:
  - `issues_write`: boolean, default false. Aktiviert Stage 2 (Regression-Ticket) nur bei `true`
  - `regression_label`: string, default "regression". Label für Regression-Issues
  - `trend_issue_number`: optional, explizite Trend-Issue-Nummer
  - Hinweis: Stage 2 läuft nur auf `main` bei manuellem Trigger mit `issues_write=true`

## Lokaler Test
```powershell
# Stage 1 & 2: Observer + Ticket-Automation (dry-run)
C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\.venv\Scripts\python.exe tools\meta_governor_observer.py

# Stage 3: PR Guidance (requires PR context)
# In GitHub Actions on pull_request events; locally requires GITHUB_PR_JSON env
$env:GITHUB_PR_JSON='{"number":123,"title":"Test PR","base":{"ref":"main"},"head":{"ref":"feature"}}'
C:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check\.venv\Scripts\python.exe tools\meta_governor_pr_guidance.py
```

## MCP-Integration (Ausblick)
- Server-API:
  - `get_latest_eval_summary()`
  - `analyze_regression()`
  - `propose_actions()`
  - `create_or_update_issue()` (nur bei vorhandenen Permissions)
- Sicherheitsdesign: Capability-based, Rate limiting, Idempotency keys, signierter Audit-Trail
