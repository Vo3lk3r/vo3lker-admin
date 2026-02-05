from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class WorkflowValidationResult:
    ok: bool
    errors: list[str]
    normalized: dict[str, Any] | None = None


def load_available_agents(agents_md_path: Path) -> set[str]:
    """Parse AGENTS.md to extract agent names from the table."""
    if not agents_md_path.exists():
        return set()
    agents = set()
    try:
        content = agents_md_path.read_text(encoding="utf-8")
    except OSError:
        return set()

    for line in content.splitlines():
        if "| **" in line:
            name = line.split("|")[1].strip().replace("**", "")
            if name and name.lower() != "name":
                agents.add(name)
    return agents


def _normalize_steps(raw_steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = []
    for step in raw_steps:
        step_id = step.get("id")
        agent = step.get("agent")
        depends_on = step.get("depends_on")
        if depends_on is None:
            depends_on = step.get("dependencies", [])
        if depends_on is None:
            depends_on = []
        normalized.append(
            {
                "id": step_id,
                "agent": agent,
                "depends_on": list(depends_on) if isinstance(depends_on, list) else [],
            }
        )
    return normalized


def _detect_cycle(edges: dict[str, list[str]]) -> bool:
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> bool:
        if node in visited:
            return False
        if node in visiting:
            return True
        visiting.add(node)
        for dep in edges.get(node, []):
            if visit(dep):
                return True
        visiting.remove(node)
        visited.add(node)
        return False

    return any(visit(node) for node in edges)


def validate_workflow(data: dict[str, Any], available_agents: set[str] | None = None) -> WorkflowValidationResult:
    errors: list[str] = []
    if not isinstance(data, dict):
        return WorkflowValidationResult(False, ["Workflow data must be an object."])

    name = data.get("name")
    wf_id = data.get("id")
    steps = data.get("steps")

    if not isinstance(name, str) or not name.strip():
        errors.append("Workflow 'name' must be a non-empty string.")
    if not isinstance(wf_id, str) or not wf_id.strip():
        errors.append("Workflow 'id' must be a non-empty string.")
    if not isinstance(steps, list) or not steps:
        errors.append("Workflow 'steps' must be a non-empty list.")
        return WorkflowValidationResult(False, errors)

    normalized_steps = _normalize_steps(steps)
    ids = [s.get("id") for s in normalized_steps]
    if any(not isinstance(i, str) or not i.strip() for i in ids):
        errors.append("Each step must have a non-empty string 'id'.")
    if len(set(ids)) != len(ids):
        errors.append("Step ids must be unique.")

    agents = [s.get("agent") for s in normalized_steps]
    if any(not isinstance(a, str) or not a.strip() for a in agents):
        errors.append("Each step must have a non-empty string 'agent'.")

    if available_agents:
        unknown = sorted({a for a in agents if a not in available_agents})
        if unknown:
            errors.append(f"Unknown agents in workflow: {', '.join(unknown)}")

    id_set = set(ids)
    for step in normalized_steps:
        for dep in step["depends_on"]:
            if dep not in id_set:
                errors.append(f"Step '{step['id']}' depends on unknown step '{dep}'.")
            if dep == step["id"]:
                errors.append(f"Step '{step['id']}' cannot depend on itself.")

    edge_map = {step["id"]: step["depends_on"] for step in normalized_steps if isinstance(step.get("id"), str)}
    if _detect_cycle(edge_map):
        errors.append("Workflow contains cyclic dependencies.")

    if errors:
        return WorkflowValidationResult(False, errors)

    normalized = dict(data)
    normalized["steps"] = normalized_steps
    return WorkflowValidationResult(True, [], normalized=normalized)
