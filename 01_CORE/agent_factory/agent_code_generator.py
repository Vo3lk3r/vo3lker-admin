from __future__ import annotations

from pathlib import Path


def _build_source(blueprint: dict, prompt: str) -> str:
  class_name = "".join(x.capitalize() for x in blueprint["name"].split("_")) + "Agent"
  goals = ", ".join(blueprint["goals"])
  return f'''from __future__ import annotations


class {class_name}:
  """Auto-generated agent from factory blueprint."""

  def __init__(self) -> None:
    self.agent_id = "{blueprint["agent_id"]}"
    self.name = "{blueprint["name"]}"
    self.role = "{blueprint["role"]}"
    self.goals = "{goals}"
    self.system_prompt = """{prompt}"""

  def run(self, task: str) -> str:
    if not task.strip():
      return "No task provided."
    return f"[{{self.name}}] completed task: {{task}}"
'''


def generate_agent_code(blueprint: dict, prompt: str, output_dir: Path) -> Path:
  output_dir.mkdir(parents=True, exist_ok=True)
  path = output_dir / f"{blueprint['name']}_agent.py"
  path.write_text(_build_source(blueprint, prompt), encoding="utf-8")
  return path
