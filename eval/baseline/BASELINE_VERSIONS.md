# Baseline Scenario Versions

This document tracks the evolution of the baseline evaluation scenario suite.

## Version Policy

- **Semantic Versioning**: MAJOR.MINOR.PATCH
  - MAJOR: Breaking changes (scenario structure changes, API changes)
  - MINOR: New scenarios added, significant coverage improvements
  - PATCH: Bugfixes, typo corrections, metadata updates
- **Frozen Baselines**: Each version is immutable once released
- **CI Integration**: CI always uses the latest stable version
- **Drift Prevention**: New scenarios must be added via version bump, not inline edits

## Versions

### v1.0.0 (2026-01-08) - Initial Stable Release

**Status**: ✅ Stable, frozen
**File**: `scenarios_v1.0.0.jsonl`
**Scenarios**: 106 total
**Pass Rate**: 60.4% (64/106 passing)
**Git Commit**: `30fc6c0`

**Category Distribution**:
```
verify: 12
autopilot: 10
audit: 3
bootstrap: 2
cleanup: 4
doctor: 2
paths: 2
csvregister: 5
ssot: 6
blocklist: 4
manifest: 4
permissions: 4
large: 4
edgecase: 31
concurrency: 3
recovery: 3
compatibility: 4
evaluation: 3
```

**Error Categories** (42 failures):
- VALIDATION: 27 (64.3% of failures)
- CONFIG: 15 (35.7% of failures)

**Phase 3 Deliverables**:
- P3-03: Initial 80 scenarios from queries.json
- P3-05: Semantic evaluator with reason_codes + threshold tuning
- P3-06: Error categorization (ErrorClass/ExitCode/Hint mapping)
- P3-07: Expansion to 106 scenarios (+26 new scenarios)

**Key Features**:
- Comprehensive CLI command coverage (verify, autopilot, audit, etc.)
- Error path scenarios (invalid flags, missing files)
- Edge cases (unicode, encoding, large outputs, concurrency)
- Deterministic evaluation (seed=1337 for reproducibility)

**Known Limitations**:
- 39.6% failure rate (42/106 scenarios)
- High failure categories: blocklist, compatibility, csvregister, manifest, permissions, ssot (need more passing scenarios)
- Semantic evaluator uses fallback mode (no Azure OpenAI credentials)

**Next Version Roadmap**:
- v1.1.0: Add more passing scenarios for high-failure categories
- v1.2.0: Golden file / snapshot tests for key outputs
- v2.0.0: Breaking changes (new scenario structure, API changes)

---

## Version History

| Version | Date | Scenarios | Pass Rate | Git Commit | Notes |
|---------|------|-----------|-----------|------------|-------|
| v1.0.0 | 2026-01-08 | 106 | 60.4% | 30fc6c0 | Initial stable release |

---

## Usage

### Run Baseline with Specific Version

```bash
# Latest version (symlink)
python -m eval.run_baseline --scenarios eval/baseline/scenarios_v1.0.0.jsonl --out eval_out --threshold 0.70

# Specific version
python -m eval.run_baseline --scenarios eval/baseline/scenarios_v1.0.0.jsonl --out eval_out --threshold 0.70
```

### Compare Versions

```bash
# Run two versions side-by-side
python -m eval.run_baseline --scenarios eval/baseline/scenarios_v1.0.0.jsonl --out eval_out_v1 --threshold 0.70
python -m eval.run_baseline --scenarios eval/baseline/scenarios_v1.1.0.jsonl --out eval_out_v1.1 --threshold 0.70

# Diff results
diff eval_out_v1/baseline_summary.md eval_out_v1.1/baseline_summary.md
```

### Create New Version

1. Edit scenarios in `scenarios_merged.jsonl` (working copy)
2. Run baseline evaluation to verify pass rate
3. Update this BASELINE_VERSIONS.md with new version entry
4. Copy to versioned file: `cp scenarios_merged.jsonl scenarios_v1.1.0.jsonl`
5. Commit with message: `feat(baseline): release v1.1.0 with X new scenarios`
6. Update CI workflow to use new version
7. Tag Git commit: `git tag baseline-v1.1.0`

---

## Changelog Format

Each version should document:
- **Scenarios Added**: List of new scenario IDs
- **Scenarios Modified**: List of changed scenario IDs with rationale
- **Scenarios Removed**: List of deprecated scenario IDs (rare, breaking change)
- **Pass Rate Change**: Before/after metrics
- **Category Changes**: New categories or significant shifts
- **Breaking Changes**: API changes, structure changes, threshold changes

---

**Maintained By**: Vo3lk3r Evaluation Team
**Last Updated**: 2026-01-08
