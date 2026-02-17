# YouTube Factory Master Execution (30 Points)

## Immediate Focus (implemented now)
1. Harden QA gate to require stronger quality pass threshold.
2. Increase hook quality by generating and ranking more hook candidates.
3. Tighten monetization audit thresholds to match stronger QA targets.
4. Add high-quality-run-rate KPI to monetization audit.
5. Improve morning digest prioritization for monetization blockers.
6. Ignore malformed/empty step names in digest stability analysis.

## Next Delivery Waves

### Wave A: Core Quality (P0)
1. Add hook A/B generator with 20+ retained hook candidates per topic.
2. Add winner-pick scoring for hook + thumbnail before final render.
3. Add stricter caption readability checks for mobile-first safety.
4. Add style-specific visual pacing rules (tech/spiritual/mystery).
5. Add minimum scene diversity gate across rendered timeline.
6. Add "overloaded frame" detector (text density and line count).
7. Add audio chain presets (de-esser + compressor + limiter profiles).
8. Add adaptive music ducking by voice energy envelope.
9. Add fallback render graph for low-resource execution mode.
10. Add quality regression hard-stop if 7-day score trend drops.

### Wave B: Monetization Engine (P0)
1. Add mandatory conversion links in upload kit for production runs.
2. Add multiple CTA path routing based on topic/style.
3. Add basic funnel tracking schema in run manifest.
4. Add attribution checks for description + pinned comment links.
5. Add chapter keyword relevance check for monetization intent.
6. Add title intent classification (search vs browse vs conversion).
7. Add revenue readiness gate to morning digest.
8. Add per-run monetization quality score in summary.json.
9. Add offer-fit recommendations per style.
10. Add "manual upload checklist complete" gating for publish-ready state.

### Wave C: Operations + Reliability (P1)
1. Add daily trend card in morning digest (quality/hook/monetization).
2. Add batch scheduler guard to avoid overlapping heavy runs.
3. Add asset integrity scanner for media corruption and missing metadata.
4. Add artifact dedupe and retention policy by quality tier.
5. Add lock contention auto-remediation in master autopilot.
6. Add per-step SLA monitor and warning thresholds.
7. Add failure root-cause classifier with deterministic action hints.
8. Add emergency fallback mode: motion-text-only render path.
9. Add safe rollback command pack for failed deployments.
10. Add dashboard KPI overlay for "money readiness vs quality readiness".

### Wave D: Strategy + Scale (P2)
1. Add topic source stratification (evergreen/trend/news/opinion).
2. Add style portfolio allocator (core styles + exploration style).
3. Add thumbnail headline lexicon scoring from winners.
4. Add script structure optimizer (hook/setup/payoff/CTA balance).
5. Add channel benchmark ingestion refresh schedule.
6. Add performance cohort analysis by style/topic.
7. Add auto-generated weekly retro with specific fixes.
8. Add idea-to-output lead-time KPI and target.
9. Add "profit-first mode" that prioritizes highest intent topics.
10. Add monthly quality ratchet policy (raise gates only if stable).

## Execution Rule
- WIP limit remains 1 primary item at a time.
- Every change must ship with at least one verification command.
- No quality gate downgrades without explicit approval.
