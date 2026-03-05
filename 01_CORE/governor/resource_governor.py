from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ResourceHealth:
  ok: bool
  pressure: float
  reasons: list[str] = field(default_factory=list)
  metadata: dict[str, Any] = field(default_factory=dict)


class ResourceGovernor:
  def monitor_system_resources(self, usage: dict[str, float]) -> ResourceHealth:
    cpu = max(0.0, min(1.0, float(usage.get("cpu", 0.0))))
    memory = max(0.0, min(1.0, float(usage.get("memory", 0.0))))
    io = max(0.0, min(1.0, float(usage.get("io", 0.0))))
    pressure = max(cpu, memory, io)
    reasons = []
    if cpu > 0.9:
      reasons.append("cpu_high")
    if memory > 0.9:
      reasons.append("memory_high")
    if io > 0.9:
      reasons.append("io_high")
    return ResourceHealth(ok=len(reasons) == 0, pressure=round(pressure, 6), reasons=reasons, metadata={"cpu": cpu, "memory": memory, "io": io})
