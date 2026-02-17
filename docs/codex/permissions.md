# Codex Permissions (SSOT)

active_profile: STRICT_OFFLINE
allow_network_for_installs: false
allowed_hosts: []
allow_repo_local_venv: true
allow_pip_install: false
allow_npm_install: false
lockfile_policy: NO_CHANGE

diff_budget_per_loop:
  max_files: 3
  max_loc: 120

test_policy: FAST_only
fast_timeout_minutes: 5

git_write: denied_by_default
data_egress: denied
go_switch_required: true

notes:
  - `docs/codex/` updates are allowed for audit and planning.
  - Code changes outside `docs/codex/` require explicit user message `GO`.
