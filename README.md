# vo3lkr-setup-check

**Multi-phase automation orchestrator** with compliance tracking, evaluation framework, and CI quality gates.  
**Project Phase**: **Phase 4 Active** (governed multi-agent operation with phase gate evidence)

## 🌐 Metrics Dashboard
- Public URL: https://vo3lker.github.io/vo3lker-admin-pages/metrics-dashboard/
- Source: Built from this private repo and deployed to a separate public Pages repo.

## Operator Workflows
- Use `.\run_dev_agent_release_gate.ps1` for the canonical local release gate.
- Use `.\run_dev_agent_release_gate.ps1 -StopDashboardAfterCheck` to stop the dashboard cleanly after the gate run.
- Use `.\run_github_pr_prep.ps1` for read-only GitHub PR readiness checks.
- Use `.\run_github_pr_prep.ps1 -CreateDraftPr` only when you explicitly want to create a draft PR.
- Latest release-gate status: `01_CORE\dev_agent\data\release_gate_latest.json`
- Latest GitHub PR prep status: `01_CORE\dev_agent\data\github_pr_latest.json`

## 🚀 Quick Start

### Installation (pip)
```powershell
# Install from wheel (recommended)
pip install https://github.com/Vo3lk3r/vo3lker-admin/releases/download/v0.5.0/vo3lkr-0.5.0-py3-none-any.whl

# Or install from source (development)
git clone https://github.com/Vo3lk3r/vo3lker-admin.git
cd vo3lker-admin/vo3lkr-setup-check
pip install -e .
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

### Phases 6D-8: Performance Governance Framework

**👉 START HERE**: [Documentation Index](docs/phase7_8/DOCUMENTATION_INDEX.md)

- **For Executives**: [FINAL_MERGE_ASSESSMENT.md](docs/phase7_8/FINAL_MERGE_ASSESSMENT.md)
- **For Developers**: [QUICK_REFERENCE_Phase7_Phase8.md](docs/phase7_8/QUICK_REFERENCE_Phase7_Phase8.md)
- **For Architects**: [PERFORMANCE_GOVERNANCE.md](docs/PERFORMANCE_GOVERNANCE.md)
- **Detailed Comparison**: [IST_ZUSTAND_vs_ROADMAP_MATRIX.md](docs/phase7_8/IST_ZUSTAND_vs_ROADMAP_MATRIX.md)

### Prerequisites (Development Setup)
- Python 3.12+
- PowerShell 7+
- Git

### Setup (Development)
```powershell
git clone https://github.com/Vo3lk3r/vo3lker-admin.git
cd vo3lker-admin/vo3lkr-setup-check
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .[dev,eval]
pytest -q
```

## 📋 Commands

### Verify Workflow (9-Step Quality Gate)
```powershell
pwsh ./vo3lkr.ps1 verify
```

### Autopilot (Full Pipeline)
```powershell
pwsh ./vo3lkr.ps1 autopilot -Verify -Statepack
```
