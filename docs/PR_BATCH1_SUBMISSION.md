# Pull Request: Phase 3.2 Batch1 Baseline Contract Alignment

## PR Title
```
feat(p3-2): batch1 baseline contract alignment + expected-fail policy (CI-safe, deterministic)
```

## PR Description
```markdown
## Summary
- Normalized baseline scenarios (scenarios_merged.jsonl) and aligned contract keys/markers.
- Standardized meta.classification across suite: SUCCESS | EXPECTED_FAIL | REAL_BUG.
- Expected operational failures use exit_code=2 and are treated as EXPECTED_FAIL_MATCH (PASS, no penalty).
- Kept governance semantics intact: exit_code=10 remains a hard gate.

## What changed
- scenarios_merged.jsonl: classification normalization + targeted batch1 scenario fixes (exit codes / command flag removal / markers).
- Runner semantics: expected-fail handling is PASS when exit+pattern match (no NON_ZERO_EXIT penalty).
- Docs: added batch1 triage report under docs/triage/.
- Local artifacts: triage JSON moved under reports/triage/ and reports/ is gitignored.

## Evidence
- Baseline: pass-rate 100% on scenarios_merged.jsonl at threshold 0.70 (local run).
- Determinism: verify remains stable; no destructive commands allowed (command_safety_validator enforced).

## Non-goals
- No feature refactors.
- No destructive operations in CI; scenarios remain CI-safe (Smoke/Plan/DryRun only).

## Merge-Gate (Required)
- [ ] CI: ci-quality green
- [ ] Baseline run green (threshold >= 0.70)
- [ ] determinism step green
- [ ] scenario_validator green
- [ ] command_safety_validator green

## CI: Warn-only → Gate (2-step recommendation)

### Stage A (this PR)
- Keep baseline step warn-only (|| true) for 3–5 runs to confirm CI parity (paths/OS/env).

### Stage B (mini follow-up commit)
- Remove `|| true`
- Make baseline step a required check with fixed threshold (0.70) or env var:
  ```
  VO3LK3R_BASELINE_PASSRATE_MIN=0.70
  ```

## Optional: Mini-release / Versioning
- This is quality/eval infrastructure, not a breaking change:
  - Recommend **v3.2.0** if you treat Phase 3.2 as a minor increment
  - Recommend **v3.1.1** if you treat it as a patch-level hardening
```

---

## Commits Included

### 82678d5: chore(eval): normalize baseline scenarios
- Normalized eval/baseline/scenarios_merged.jsonl
- Added success/error markers to meta for validators
- Fixed exit_code defaults (0 for SUCCESS, 2 for EXPECTED_FAIL)
- Ensured both `expect` and `expected` keys present for compatibility

### d55efae: docs(p3-2): add batch1 triage report
- Moved PHASE_3_2_BATCH1_TRIAGE_COMPLETE.md → docs/triage/
- Serves as versioned documentation of batch1 analysis

### 3b7e9d3: chore: ignore local triage reports
- Removed tracked PHASE_3_2_TRIAGE_SUMMARY.json (local artifact)
- Moved to reports/triage/ (ignored via .gitignore)
- Committed .gitignore update

---

## Verification Checklist

### Local Validation
- [x] scenario_validator.py: 106/106 scenarios valid
- [x] command_safety_validator.py: 106/106 safe, 0 warn
- [x] eval.run_baseline: pass_rate 1.000 (threshold 0.70)
- [x] pytest smoke: exit_code 0

### Classification Distribution
- SUCCESS: 76
- EXPECTED_FAIL: 30
- REAL_BUG: 0

### Expected-Fail Details
- exit_code=2 scenarios: 30
- Policy: treated as EXPECTED_FAIL_MATCH (PASS, no penalty in baseline)

---

## How to Submit

### Option A: Via GitHub Web UI
1. Navigate to https://github.com/Vo3lk3r/vo3lker-admin/
2. Click **Pull Requests** → **New Pull Request**
3. Set base & compare:
   - Base: `main`
   - Compare: `feat/phase3-2-batch1`
4. Copy PR Title from section above
5. Copy PR Description from section above
6. Click **Create Pull Request**

### Option B: Via GitHub CLI (PowerShell)

**Quick auto-fill** (minimum effort):
```powershell
gh pr create --base main --head feat/phase3-2-batch1 --fill
gh pr view --web
```

**Explicit title & body** (recommended):
```powershell
$title = "feat(p3-2): batch1 baseline contract alignment + expected-fail policy (CI-safe, deterministic)"
$body = @"
## Summary
- Normalized baseline scenarios (scenarios_merged.jsonl) and aligned contract keys/markers.
- Standardized meta.classification across suite: SUCCESS | EXPECTED_FAIL | REAL_BUG.
- Expected operational failures use exit_code=2 and are treated as EXPECTED_FAIL_MATCH (PASS, no penalty).
- Kept governance semantics intact: exit_code=10 remains a hard gate.

## What changed
- scenarios_merged.jsonl: classification normalization + targeted batch1 scenario fixes (exit codes / command flag removal / markers).
- Runner semantics: expected-fail handling is PASS when exit+pattern match (no NON_ZERO_EXIT penalty).
- Docs: added batch1 triage report under docs/triage/.
- Local artifacts: triage JSON moved under reports/triage/ and reports/ is gitignored.

## Evidence
- Baseline: pass-rate 100% on scenarios_merged.jsonl at threshold 0.70 (local run).
- Determinism: verify remains stable; no destructive commands allowed (command_safety_validator enforced).

## Non-goals
- No feature refactors.
- No destructive operations in CI; scenarios remain CI-safe (Smoke/Plan/DryRun only).

## Merge-Gate (Required)
- [ ] CI: ci-quality green
- [ ] Baseline run green (threshold >= 0.70)
- [ ] determinism step green
- [ ] scenario_validator green
- [ ] command_safety_validator green

## CI: Warn-only → Gate (2-step recommendation)

### Stage A (this PR)
- Keep baseline step warn-only (|| true) for 3–5 runs to confirm CI parity (paths/OS/env).

### Stage B (mini follow-up commit)
- Remove `|| true`
- Make baseline step a required check with fixed threshold (0.70) or env var:
  VO3LK3R_BASELINE_PASSRATE_MIN=0.70

## Optional: Mini-release / Versioning
- This is quality/eval infrastructure, not a breaking change:
  - Recommend v3.2.0 if you treat Phase 3.2 as a minor increment
  - Recommend v3.1.1 if you treat it as a patch-level hardening
"@

gh pr create --base main --head feat/phase3-2-batch1 --title $title --body $body
gh pr view --web
```

---

## Merge-Gate Checklist (BEFORE merging)

**WICHTIG**: Nicht überspringen! Diese Gates müssen GRÜN sein.

### CI Checks
- [ ] `ci-quality`: All linting/formatting passed
- [ ] `scenario_validator`: 106 scenarios valid
- [ ] `command_safety_validator`: 106 safe, 0 warn
- [ ] `eval.run_baseline`: pass_rate >= 0.70
- [ ] `determinism`: scenario+baseline stable across runs

### Diff Inspection
- [ ] No new artifacts in diff:
  - ❌ `reports/`, `eval_out/`, `coverage.xml`, `.pytest_cache`, `.venv`, `audit.log`, `*.zip`
  - ✅ Expected: `scenarios_merged.jsonl`, `docs/triage/`, `.gitignore` updates only
- [ ] No unintended deletions or renames
- [ ] All commits have meaningful messages

### Merge Strategy
**Recommended**: **Squash & Merge**
- Creates single clean commit on main: `feat(p3-2): batch1 baseline contract alignment + ...`
- Preserves full history in PR timeline
- Makes bisecting easier if issues arise later

```
Commit message on main:
feat(p3-2): batch1 baseline contract alignment + expected-fail policy (CI-safe, deterministic)
```

---

## Post-Merge (Stage B: Gate Hardening)

**Timing**: After this PR merges and CI runs 3–5 times successfully (monitor for CI parity).

### Local Verification (on main)

```powershell
# Switch and sync
git switch main
git pull

# Run quick smoke tests
pytest -q --tb=short

# Run baseline (must pass)
python -m eval.run_baseline --scenarios eval/baseline/scenarios_merged.jsonl --out eval_out --threshold 0.70
# Expected: pass_rate >= 0.70

# Check scenario and command validators
python tools/scenario_validator.py
python tools/command_safety_validator.py
```

### Create Stage B Follow-up PR

```powershell
# Create new branch for gate hardening
git checkout -b chore/baseline-gate-hardening

# Edit .github/workflows/ci-quality.yml (or wherever baseline step lives)
# CHANGE: Remove `|| true` (make it fail on error)
# ADD: Set threshold env var if not already present

# Minimal diff example:
#
# Before:
#   - name: Baseline
#     run: |
#       python -m eval.run_baseline ... || true
#
# After:
#   - name: Baseline
#     run: |
#       python -m eval.run_baseline ...
#     env:
#       VO3LK3R_BASELINE_PASSRATE_MIN: "0.70"

# Stage and commit
git add .github/workflows/ci-quality.yml
git commit -m "chore(ci): make baseline step a required gate (threshold 0.70)"

# Push
git push -u origin chore/baseline-gate-hardening

# Create PR
gh pr create --base main --head chore/baseline-gate-hardening --fill
# Or via Web UI: https://github.com/Vo3lk3r/vo3lker-admin/compare/main...chore/baseline-gate-hardening
```

### Stage B Checklist
- [ ] Stage A PR merged and CI stable (3–5 runs)
- [ ] All validators pass locally
- [ ] `|| true` removed from baseline step
- [ ] Threshold env var set (VO3LK3R_BASELINE_PASSRATE_MIN=0.70)
- [ ] Stage B PR created and merged
- [ ] CI shows baseline as required gate ✅

### Future: Threshold Tuning
After Stage B stabilizes (1-2 weeks):
- Monitor pass-rate trend
- If consistently >= 0.80, consider: `VO3LK3R_BASELINE_PASSRATE_MIN=0.80`
- Make small increments (0.70 → 0.75 → 0.80); never jump > 5 percentage points at once

---

## References
- Triage Report: [docs/triage/PHASE_3_2_BATCH1_TRIAGE_COMPLETE.md](docs/triage/PHASE_3_2_BATCH1_TRIAGE_COMPLETE.md)
- Baseline Summary: [eval_out_expanded/baseline_summary.md](eval_out_expanded/baseline_summary.md)
- Baseline Results: [eval_out_expanded/baseline_results.json](eval_out_expanded/baseline_results.json)
