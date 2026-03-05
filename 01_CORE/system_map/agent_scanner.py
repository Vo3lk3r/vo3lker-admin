from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class AgentRecord:
  agent_id: str
  path: str
  capabilities: list[str] = field(default_factory=list)
  memory_bindings: list[str] = field(default_factory=list)
  workflow_bindings: list[str] = field(default_factory=list)
  files: list[str] = field(default_factory=list)


class AgentScanner:
  def __init__(self, root: str | Path) -> None:
    self.root = Path(root).resolve()
    self._candidate_roots = [
      self.root / "agents",
      self.root / "01_CORE" / "agents",
      self.root / "01_CORE" / "agent_runtime",
      self.root / "01_CORE" / "agent_registry",
    ]

  def scan_agents(self) -> list[AgentRecord]:
    records: list[AgentRecord] = []
    for base in self._candidate_roots:
      if not base.exists() or not base.is_dir():
        continue
      for entry in sorted([x for x in base.iterdir() if x.is_dir()], key=lambda x: x.name.lower()):
        files = [x for x in entry.rglob("*") if x.is_file()]
        rel_files = [str(x.relative_to(self.root)).replace("\\", "/") for x in files]
        capabilities = self._infer_capabilities(entry.name, rel_files)
        memory_bindings = [p for p in rel_files if "memory" in p.lower() or "context" in p.lower()]
        workflow_bindings = [p for p in rel_files if "workflow" in p.lower() or "orchestr" in p.lower()]
        records.append(
          AgentRecord(
            agent_id=entry.name,
            path=str(entry.relative_to(self.root)).replace("\\", "/"),
            capabilities=capabilities,
            memory_bindings=memory_bindings,
            workflow_bindings=workflow_bindings,
            files=rel_files,
          )
        )
    dedup: dict[str, AgentRecord] = {}
    for record in records:
      dedup_key = f"{record.path}:{record.agent_id}"
      dedup[dedup_key] = record
    return list(dedup.values())

  def to_dict(self, agents: list[AgentRecord]) -> list[dict[str, Any]]:
    return [
      {
        "agent_id": x.agent_id,
        "path": x.path,
        "capabilities": x.capabilities,
        "memory_bindings": x.memory_bindings,
        "workflow_bindings": x.workflow_bindings,
        "files": x.files,
      }
      for x in agents
    ]

  def _infer_capabilities(self, agent_name: str, files: list[str]) -> list[str]:
    bag = " ".join([agent_name] + files).lower()
    capabilities: list[str] = []
    lookup = {
      "planning": ["plan", "planner", "strategy"],
      "execution": ["run", "exec", "runtime"],
      "memory": ["memory", "context"],
      "communication": ["message", "communication", "bus"],
      "governance": ["trust", "guard", "policy", "govern"],
      "recovery": ["recover", "retry", "rollback"],
      "observability": ["telemetry", "metric", "log", "dashboard"],
    }
    for capability, tokens in lookup.items():
      if any(token in bag for token in tokens):
        capabilities.append(capability)
    return sorted(capabilities)
