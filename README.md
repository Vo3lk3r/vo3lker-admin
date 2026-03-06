# vo3lkr-setup-check

**Multi-phase automation orchestrator** with compliance tracking, evaluation framework, and CI quality gates.  
**Project Phase**: **Phase 4 Active** (governed multi-agent operation with phase gate evidence)

## 🌐 Metrics Dashboard
- Public URL: https://vo3lker.github.io/vo3lker-admin-pages/metrics-dashboard/
- Source: Built from this private repo and deployed to a separate public Pages repo.

## Operator Workflows
- Use `.\run_dev_agent_release_gate.ps1` for the canonical local release gate.
- Use `.\run_dev_agent_release_gate.ps1 -StopDashboardAfterCheck` to stop the dashboard cleanly after the gate run.
- On branches that do not carry the older root-level dashboard/healthcheck wrappers, the release gate stays `main`-compatible and records reduced coverage instead of failing on missing legacy entrypoints.
- Use `.\run_github_pr_prep.ps1` for read-only GitHub PR readiness checks.
- Use `.\run_github_pr_prep.ps1 -CreateDraftPr` only when you explicitly want to create a draft PR.
- Use `.\run_github_pr_status.ps1` to read PR review/check status and current merge readiness from GitHub.
- GitHub runners accept `GITHUB_TOKEN` or `GH_TOKEN` from process, user, or machine environment and record the resolved token source in their JSON output.
- Latest release-gate status: `01_CORE\dev_agent\data\release_gate_latest.json`
- Latest GitHub PR prep status: `01_CORE\dev_agent\data\github_pr_latest.json`
- Latest GitHub PR status: `01_CORE\dev_agent\data\github_pr_status_latest.json`

## 🚀 Quick Start

### Installation (pip)
```powershell
pip install https://github.com/Vo3lk3r/vo3lker-admin/releases/download/v0.5.0/vo3lkr-0.5.0-py3-none-any.whl
```

### Usage (CLI)
```powershell
vo3lkr --help
vo3lkr verify
vo3lkr eval
vo3lkr audit
vo3lkr doctor
```

📦 **For detailed packaging workflow**: See [PACKAGING.md](PACKAGING.md)

### Task Workflow (Templates)
Use the standardized task templates to create a new task ticket + review report folder.

```powershell
pwsh ./tools/new_task_folder.ps1 -Title "Arbeitsmodell Setup" -Root .
```

Templates live in:
- `docs/tasks/templates/TASK_TICKET_TEMPLATE_DE.md`
- `docs/tasks/templates/REVIEW_REPORT_TEMPLATE_DE.md`
- `docs/tasks/templates/CODEX_TASK_PROMPT_SKELETON_EN.md`
- `docs/tasks/templates/PLANS_MD_SKELETON_EN.md`

## 📚 Documentation

**👉 START HERE**: [Documentation Index](docs/phase7_8/DOCUMENTATION_INDEX.md)

- [FINAL_MERGE_ASSESSMENT.md](docs/phase7_8/FINAL_MERGE_ASSESSMENT.md)
- [QUICK_REFERENCE_Phase7_Phase8.md](docs/phase7_8/QUICK_REFERENCE_Phase7_Phase8.md)
- [PERFORMANCE_GOVERNANCE.md](docs/PERFORMANCE_GOVERNANCE.md)
- [IST_ZUSTAND_vs_ROADMAP_MATRIX.md](docs/phase7_8/IST_ZUSTAND_vs_ROADMAP_MATRIX.md)
