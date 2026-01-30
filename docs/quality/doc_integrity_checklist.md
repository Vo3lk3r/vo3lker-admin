# Documentation Integrity Checklist

This checklist ensures compliance with the VO3LK3R Documentation Governance rules (G0-G6).

## [G0] SSOT Supremacy
- [ ] `phase_registry.yml` is the sole source for phase statuses.
- [ ] `capabilities.csv` is the sole source for capability mapping.
- [ ] `benchmarks.yml` is the sole source for metric numbers.
- [ ] `manifest.json` is the sole source for evidence IDs.

## [G1] Evidence Verification
- [ ] Every "Verified" status has a corresponding `EVID-xxx`.
- [ ] Claims without evidence are downgraded to `Implemented` or `Partial`.
- [ ] `manifest.json` entries point to valid files.

## [G2] Link Integrity
- [ ] No absolute file paths present.
- [ ] All links are repo-relative.

## [G3] Metric Purity
- [ ] Metrics in Markdown files match `benchmarks.yml` exactly.
- [ ] Context (scope/env/N/date) is provided for all metrics.

## [G4] Roadmap Separation
- [ ] `ROADMAP.md` contains only Vision/Planned/Partial/Conceptual items.
- [ ] `AGENTS.md` contains only Operational/Executable content.
- [ ] "Post-Singularity" items are labeled as "Conceptual/Non-Executable".

## [G5] Security Wording
- [ ] Quantum/Lattice references include simulation disclaimer.
- [ ] No security guarantees without explicit evidence.

## [G6] No Fabrication
- [ ] No invented data or metrics.
- [ ] "TODO: add evidence" used where data is missing.
