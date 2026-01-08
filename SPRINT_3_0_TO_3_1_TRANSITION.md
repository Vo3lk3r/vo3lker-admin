# Sprint 3.0 → Sprint 3.1 Transition Plan

**Current State**: Sprint 3.0 complete and committed
**Next Phase**: Sprint 3.1 - Evaluation Improvements & Advanced Tracing
**Timeline**: 2 weeks (estimated)

---

## Sprint 3.1 Objectives

1. **Improve evaluation framework** to increase pass-rate from 46.4% → 70%+
2. **Extend distributed tracing** for multi-agent workflows
3. **Add real-time CLI feedback** for agent execution
4. **Custom evaluator templates** for domain-specific checks

---

## Tasks (from PHASE_3_BACKLOG.csv)

### P3-03: Workflow Configuration (YAML-based) - **DEFERRED**
- **Type**: Infrastructure
- **Effort**: 2 days (150 lines)
- **Status**: Deferred (not critical for Sprint 3.0 foundation)
- **Purpose**: YAML schema for workflow definitions
- **Can be picked up in Sprint 3.1 or later**

### P3-05: Evaluation Dataset Expansion
- **Type**: Testing
- **Effort**: 4 days (200 lines)
- **Estimated Delivery**: End of Sprint 3.1
- **Purpose**: Expand test dataset from 50 → 100+ scenarios
- **Includes**: Additional edge cases, failure modes, recovery scenarios

### P3-06: Custom Evaluator Templates
- **Type**: Feature
- **Effort**: 5 days (250 lines)
- **Estimated Delivery**: Mid-late Sprint 3.1
- **Purpose**: Template system for building domain-specific evaluators
- **Example Use**: Legal case evaluators, compliance checkers, etc.

### P3-07: Real-time Evaluation CLI
- **Type**: Feature
- **Effort**: 5 days (300 lines)
- **Estimated Delivery**: End of Sprint 3.1
- **Purpose**: CLI tool for real-time agent execution + evaluation feedback
- **Features**: Progress bars, live metrics, error reporting

### P3-08: Distributed Tracing
- **Type**: Infrastructure
- **Effort**: 5 days (250 lines)
- **Status**: For Sprint 3.2 (dependent on Sprint 3.1 completion)
- **Purpose**: Trace spans across multiple agents in parallel
- **Integration**: OpenTelemetry OTLP with AI Toolkit

### P3-09: Custom Metrics
- **Type**: Feature
- **Effort**: 4 days (200 lines)
- **Status**: For Sprint 3.2
- **Purpose**: Token usage, latency percentiles, throughput metrics
- **Includes**: Metric export to Prometheus/Grafana

---

## Current Evaluation Metrics

**Baseline** (as of Sprint 3.0):
- **Overall Pass-Rate**: 46.4%
- **Step Accuracy**: 90.2% (46/51)
- **Data Integrity**: 100% (51/51)
- **Completion Rate**: 100% (51/51)
- **Semantic Quality**: 78.4% (40/51)

**Phase 3 Target**:
- **Overall Pass-Rate**: 70%+ (was 46.4%)
- **Step Accuracy**: 95%+ (improve from 90.2%)
- **Semantic Quality**: 90%+ (improve from 78.4%)

**Strategy for Improvement**:
1. Increase test dataset quality (P3-05)
2. Add specialized evaluators for domain-specific checks (P3-06)
3. Improve semantic evaluator prompts (AI model tuning)
4. Real-time feedback for quick iteration (P3-07)

---

## Pre-Sprint 3.1 Checklist

- ✅ Sprint 3.0 committed and tested (4c82003)
- ✅ All 132 tests passing
- ✅ Agent Orchestrator foundation stable
- ⏳ Create PR: feat/phase3-orchestration → main (for review)
- ⏳ Merge Sprint 3.0 to main (pending approval)
- ⏳ Create new branch for Sprint 3.1: `feat/phase3-evaluation`

---

## Sprint 3.1 Development Order

### Week 1
1. **Day 1-2**: Setup Sprint 3.1 branch, backlog refinement
2. **Day 2-4**: Implement P3-05 (Evaluation Dataset Expansion)
   - Analyze current 50-scenario dataset
   - Identify gaps and failure modes
   - Add 50+ new scenarios
   - Update eval/queries_expanded.json and eval/responses_expanded.json
   - Target: 100 total scenarios (up from 50)

3. **Day 4-5**: Start P3-06 (Custom Evaluator Templates)
   - Create base template class
   - Implement 2-3 example templates
   - Document template API

### Week 2
4. **Day 6-8**: Complete P3-06 (Custom Evaluator Templates)
   - Finish template system
   - Add validation and error handling
   - Update docs

5. **Day 8-10**: Implement P3-07 (Real-time Evaluation CLI)
   - Build CLI interface
   - Add progress visualization
   - Integrate with orchestrator
   - Real-time metric reporting

6. **Day 10**: Testing, optimization, documentation
   - Verify pass-rate improvements
   - Run full test suite
   - Update PHASE_3_PLAN.md

---

## Success Criteria for Sprint 3.1

- ✅ 100+ evaluation scenarios (up from 50)
- ✅ Pass-rate: 70%+ (up from 46.4%)
- ✅ Custom evaluator templates working
- ✅ Real-time CLI tool functional
- ✅ 50+ new tests (bringing total to 182+)
- ✅ Full test suite passing
- ✅ Branch merged to main

---

## Known Blockers / Dependencies

1. **P3-03 (Workflow Configuration)** - Deferred
   - Not critical for core agent functionality
   - Can be added later if needed for specific workflows
   - Current JSON-based approach sufficient

2. **Tracing Framework** (P3-08, P3-09) - Dependent on P3-05, P3-06, P3-07
   - Should be scheduled for Sprint 3.2
   - Requires stable evaluation framework first

3. **Azure OpenAI Integration** (Semantic Evaluator)
   - Already working in Phase 2
   - May need tuning in Sprint 3.1 for better scores

---

## Documentation Updates Needed

After Sprint 3.1:
- [ ] Update PHASE_3_PLAN.md with Sprint 3.1 results
- [ ] Update AGENTS.md with Sprint 3.1 metrics
- [ ] Create EVALUATION_GUIDE.md (custom evaluator templates)
- [ ] Create CLI_REFERENCE.md (real-time evaluation tool)
- [ ] Update README.md with new features

---

## Estimated Timeline

| Milestone | Date | Status |
|-----------|------|--------|
| Sprint 3.0 Complete | Jan 8 | ✅ Done |
| PR Review & Merge | Jan 9-10 | ⏳ Pending |
| Sprint 3.1 Start | Jan 11 | ⏳ Waiting |
| P3-05 Complete | Jan 14-15 | ⏳ Scheduled |
| P3-06 Complete | Jan 17-18 | ⏳ Scheduled |
| P3-07 Complete | Jan 21-22 | ⏳ Scheduled |
| Sprint 3.1 Merge | Jan 23 | ⏳ Estimated |
| Sprint 3.2 Start | Jan 24 | ⏳ Planning |

---

## Quick Start for Sprint 3.1

```bash
# After Sprint 3.0 is merged to main:
git checkout main
git pull
git checkout -b feat/phase3-evaluation

# Update backlog with Sprint 3.1 tasks
cp PHASE_3_BACKLOG.csv SPRINT_3_1_BACKLOG.csv

# Start with P3-05 (Dataset Expansion)
# - Review eval/queries.json structure
# - Identify gaps in coverage
# - Add new test scenarios
# - Increase from 50 → 100 scenarios
```

---

**Status**: Ready for Sprint 3.1 planning
**Next Action**: Create PR for feat/phase3-orchestration → main for review

