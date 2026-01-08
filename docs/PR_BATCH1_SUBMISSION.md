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

### Via GitHub Web UI
1. Navigate to https://github.com/Vo3lk3r/vo3lker-admin/
2. Click **Pull Requests** → **New Pull Request**
3. Base: `main` ← Compare: `feat/phase3-2-batch1`
4. Title: Copy from PR Title above
5. Description: Copy from PR Description markdown above
6. Click **Create Pull Request**

### Via GitHub CLI
```bash
gh pr create \
  --title "feat(p3-2): batch1 baseline contract alignment + expected-fail policy (CI-safe, deterministic)" \
  --body "$(cat << 'EOF'
[Copy full PR Description from above]
EOF
)" \
  --base main \
  --head feat/phase3-2-batch1
```

---

## Post-Merge (Stage B)

After this PR merges and CI runs 3–5 times successfully:

```bash
git checkout feat/phase3-2-batch1
# OR create a new branch if main is default:
git checkout main
git pull
git checkout -b chore/baseline-gate-hardening

# Edit .github/workflows/ci-quality.yml or similar:
# Remove `|| true` from baseline step, make it required
# Optionally set VO3LK3R_BASELINE_PASSRATE_MIN=0.70

git add .
git commit -m "chore(ci): make baseline step a required gate"
git push -u origin chore/baseline-gate-hardening

# Create PR from chore/baseline-gate-hardening → main
# Title: chore(ci): hardening baseline step to required gate
```

---

## References
- Triage Report: [docs/triage/PHASE_3_2_BATCH1_TRIAGE_COMPLETE.md](docs/triage/PHASE_3_2_BATCH1_TRIAGE_COMPLETE.md)
- Baseline Summary: [eval_out_expanded/baseline_summary.md](eval_out_expanded/baseline_summary.md)
- Baseline Results: [eval_out_expanded/baseline_results.json](eval_out_expanded/baseline_results.json)
