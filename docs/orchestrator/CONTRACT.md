# Orchestrator Contract

## Scope
The orchestrator provides deterministic, idempotent coordination for IO-bound agents. All outputs are written **only** inside the provided `out_dir`.

## Inputs
`run_agents_parallel(agents, case_id, payload, out_dir, trace_id=None, max_workers=None)`

- `agents`: iterable of callables accepting `AgentInput` and returning `AgentResult`.
- `case_id`: stable identifier for the run.
- `payload`: JSON-serializable dict used for deterministic trace ID derivation.
- `out_dir`: output directory; orchestrator must **not** write outside this path.
- `trace_id`: optional override; defaults to deterministic hash of `case_id + payload`.
- `max_workers`: optional thread pool limit.

## Outputs
`OrchestratorResult` with:
- `case_id`, `trace_id`
- `duration_ms`
- `exit_code` (see policy below)
- `agent_results`: sorted by `agent_id`
- `errors`: aggregated, deterministic ordering

## Exit Code Policy
- `0 (SUCCESS)`: all agents completed with `exit_code=0`.
- `10 (AGENT_FAILURE)`: one or more agents returned non-zero exit codes.
- `5 (RUNTIME)`: orchestrator caught an exception while running agents.

Error categories map to the repo error framework: `config`, `validation`, `integrity`, `runtime`, `compliance`, `io`, `state`, `unknown`.

## Determinism Rules
- `trace_id` is derived from a stable SHA-256 of `case_id` + JSON-serialized `payload` (sorted keys).
- All lists are sorted (`agent_results` by `agent_id`, artifacts by `path`).
- JSON metadata uses `sort_keys=True` with canonical separators.
- Timestamps are stored **only** in `*.meta.json` and derive from artifact `mtime` (stable source).

## Idempotency Rules
- Artifacts are written via `write_artifact` which computes a content hash.
- If a file already exists with the same hash, the artifact is **reused** (no rewrite).
- Re-runs do not create duplicate artifacts.

## Locking Strategy
- Each artifact path uses a sibling `.lock` file.
- Locks are acquired with `os.O_EXCL` and short polling; writes are atomic via temp file + `os.replace`.
- Only the artifact path is locked, enabling safe parallel writes for different files.

## Trace Propagation
Agents receive `AgentInput.trace_id` and must forward it into any downstream logs or metadata.

## No Side Effects
The orchestrator validates that every artifact path resolves within `out_dir`. Any attempt to escape the directory is rejected.
