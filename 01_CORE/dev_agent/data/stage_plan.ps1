[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$root = "
C:\Users\volke\Vo3lk3r
"
Push-Location $root
try {
  git add -- '01_CORE/dev_agent/README.md'
  git add -- '01_CORE/dev_agent/data/commit_plan.json'
  git add -- '01_CORE/dev_agent/data/commit_plan.md'
  git add -- '01_CORE/dev_agent/data/commit_prep.json'
  git add -- '01_CORE/dev_agent/data/commit_prep.md'
  git add -- '01_CORE/dev_agent/data/dev_agent_status.json'
  git add -- '01_CORE/dev_agent/data/latest.json'
  git add -- '01_CORE/dev_agent/data/release_prep.json'
  git add -- '01_CORE/dev_agent/data/release_prep.md'
  git add -- '01_CORE/dev_agent/data/stage_plan.ps1'
  git add -- '01_CORE/dev_agent/data/verify_latest.json'
  git add -- '01_CORE/dev_agent/data/verify_report.json'
  git add -- '01_CORE/dev_agent/data/verify_report.md'
  git add -- '01_CORE/dev_agent/dev_agent_status.schema.json'
  git add -- '01_CORE/ops/vo3lkr.ps1'
  git add -- '01_CORE/ops/vo3lkr_menu.ps1'
  git add -- '01_CORE/system_map/dependency_mapper.py'
  git add -- '01_CORE/system_map/system_map_engine.py'
  git add -- '01_CORE/system_map/system_scanner.py'
  git add -- '05_SCRIPTS/tasks/README_DE.md'
  git add -- '05_SCRIPTS/tasks/install_dev_agent_daily_task.ps1'
  git add -- 'README.md'
  git add -- 'docs/WORKSPACE_MAP.md'
  git add -- 'run_control_menu.cmd'
  git add -- 'run_control_menu.ps1'
  git add -- 'run_dev_agent.cmd'
  git add -- 'run_dev_agent.ps1'
  git add -- 'run_dev_agent_bootstrap.ps1'
  git add -- 'run_dev_agent_commit_prep.ps1'
  git add -- 'run_dev_agent_daily.ps1'
  git add -- 'run_dev_agent_status.ps1'
  git add -- 'run_dev_agent_verify.ps1'
  git add -- 'run_vo3lkr_menu.cmd'
  git add -- 'run_vo3lkr_menu.ps1'
  git add -- 'run_dev_agent_commit_plan.ps1'
  git add -- 'run_dev_agent_release_prep.ps1'
  git add -- 'run_dev_agent_stage_apply.ps1'
  git add -- 'run_dev_agent_stage_plan.ps1'
} finally {
  Pop-Location
}

Write-Host "Stage-Plan vorbereitet. Es wurde nichts automatisch committed."
