# Workflow Ownership Matrix

## Scope
Neue Quality-/Governance-Workflows in `.github/workflows/`.

| Workflow | Owner | Purpose | Rollback |
|---|---|---|---|
| `gate-matrix-validate.yml` | Platform/Ops | Validiert Gate-Matrix-Konfig | Workflow deaktivieren oder Datei entfernen |
| `kpi-data-contract.yml` | Platform/Ops | KPI-Snapshot Contract Check | Workflow deaktivieren |
| `weekly-reports.yml` | Operations | Wöchentliche Reports | Workflow deaktivieren |
| `report-retention.yml` | Operations | Report-Aufbewahrung steuern | Workflow deaktivieren |
| `security-smoke.yml` | Security | Security Smoke auf Tooling | Workflow deaktivieren |
| `test-impact.yml` | QA/Platform | Impact-Analyse vor/bei PRs | Workflow deaktivieren |
| `docs-drift.yml` | Docs/Platform | Dokumentationsdrift erkennen | Workflow deaktivieren |
| `release-readiness.yml` | Release Mgmt | Release Readiness Gate | Workflow deaktivieren |
| `governance-ledger-hygiene.yml` | Governance | Hygiene des Decision Ledgers | Workflow deaktivieren |
| `duplicate-script-audit.yml` | Platform | Doppelungen im Tooling erkennen | Workflow deaktivieren |
| `workflow-generator-check.yml` | Platform | Generator-Konsistenz prüfen | Workflow deaktivieren |
| `phase-consolidated-run.yml` | Platform | Phasenlauf konsolidiert ausführen | Workflow deaktivieren |
| `decision-ledger-guard.yml` | Governance | Decision-Logging Guardrails | Workflow deaktivieren |
| `event-emitter-smoke.yml` | Platform | Event-Emitter Smoke Test | Workflow deaktivieren |
| `quality-gate-unified.yml` | Platform/Ops | Vereinheitlichtes Quality Gate | Workflow deaktivieren |
| `quality-gate-go-no-go.yml` | Leadership/Ops | Go/No-Go Entscheidung | Workflow deaktivieren |
| `quality-gate-activate-hardened-strict.yml` | Platform/Ops | Hardened Profil aktivieren | Workflow deaktivieren |
| `branch-protection-policy-audit.yml` | Security/Platform | Branch-Policy Audit | Workflow deaktivieren |
| `phase14-compliance-evidence-pack-quarterly.yml` | Compliance | Quartalsweiser Evidence Pack | Workflow deaktivieren |
| `phase14-midterm-readiness-weekly.yml` | Governance/Ops | Woechentlicher Midterm-Readiness-Review inkl. Risiko-Rebaseline | Workflow deaktivieren |
| `phase14-exit-phase15-entry-gate-weekly.yml` | Governance/Ops | Woechentliches Exit/Entry-Gate fuer Phase14->Phase15 | Workflow deaktivieren |
| `phase15-governance-dashboard-weekly.yml` | Governance/Ops | Woechentliches Governance-Dashboard fuer Phase 15 | Workflow deaktivieren |
| `phase15-risk-register-automation-weekly.yml` | Governance/Ops | Woechentliche Risiko-Register-Automation fuer Phase 15 | Workflow deaktivieren |
| `phase15-incident-recovery-monthly.yml` | Governance/Ops | Monatliches Cross-Phase Incident-Recovery-Programm fuer Phase14/Phase15 | Workflow deaktivieren |
| `phase15-eval-profile-lifecycle-weekly.yml` | Governance/Ops | Woechentliches Eval-Lifecycle-Gate fuer Phase 15 | Workflow deaktivieren |
| `phase15-cross-agent-slo-burnrate-weekly.yml` | Governance/Ops | Woechentliches Cross-Agent-SLO-Burnrate-Tracking fuer Phase 15 | Workflow deaktivieren |
| `phase15-compliance-evidence-pack-quarterly.yml` | Compliance | Quartalsweiser Compliance-Evidence-Pack fuer Phase 15 | Workflow deaktivieren |
| `phase15-midterm-readiness-weekly.yml` | Governance/Ops | Woechentlicher Midterm-Readiness-Review inkl. Risiko-Rebaseline fuer Phase 15 | Workflow deaktivieren |
| `phase15-exit-phase16-entry-gate-weekly.yml` | Governance/Ops | Woechentliches Exit/Entry-Gate fuer Phase15->Phase16 | Workflow deaktivieren |
