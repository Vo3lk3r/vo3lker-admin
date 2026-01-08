# Baseline Scenario Contract

## File format
- Use **JSONL**: one JSON object per line.
- Location recommendation:
  - `eval/baseline/scenarios.jsonl`

## Required fields
- `id` (deterministic, stable)
- `category` (grouping)
- `input.prompt` (the query/prompt)

## Optional fields
- `input.context`, `input.flags`
- `expect.*` for simple assertions
- `meta.*` for source/tags

## Determinism rules
- Scenario IDs must never change once added.
- Runner sorts scenarios by `id` (stable order).
- Runner prints git sha and seed value.
