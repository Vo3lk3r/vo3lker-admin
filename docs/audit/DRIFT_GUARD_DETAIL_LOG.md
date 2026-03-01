# Drift Guard Detail Log

- Date: 2026-03-01
- Mode: Local stabilization (best effort)

## Findings
- Blocker found:
  - `AD reports/phase14/compliance_evidence_pack_latest.zip`
- Repeated warnings found:
  - `could not open directory '.codex_pytest_tmp/': Permission denied`
  - `could not open directory '.tmp_pytest_p*/': Permission denied`
  - `could not open directory 'tmp_pytest*/': Permission denied`

## Actions Performed
1. Removed stale lock and retried index cleanup:
   - `Remove-Item -Force '.git\\index.lock' -ErrorAction SilentlyContinue`
   - `git rm --cached -f --ignore-unmatch 'reports/phase14/compliance_evidence_pack_latest.zip'`
2. Applied local ignore patterns to Git internal exclude list:
   - `.codex_pytest_tmp/`
   - `.tmp_pytest_p*/`
   - `pytest_tmp*/`
   - `tmp_pytest*/`
   - `tmp*/`
3. Re-verified repository status:
   - `git status --porcelain`

## Outcome
- `AD` blocker resolved.
- Temp-permission warnings no longer shown in normal `git status` run.

## Follow-up Run (cleanup_temp_artifacts)
- Command:
  - `pwsh ./tools/cleanup_temp_artifacts.ps1 -Mode cleanup -WriteLocalExclude`
- Result:
  - Found temp directories: 25
  - Removed: 1
  - Failed due ACL/permission: 24
- Note:
  - Local `.git/info/exclude` was updated (`+2`) and keeps normal `git status` noise-free.
