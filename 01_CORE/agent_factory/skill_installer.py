from __future__ import annotations

import json
from pathlib import Path


def install_skills(agent_name: str, skills: list[str], install_dir: Path) -> dict:
  install_dir.mkdir(parents=True, exist_ok=True)
  installed = sorted({skill.strip() for skill in skills if skill.strip()})
  artifact = install_dir / f"{agent_name}_skills.json"
  payload = {"agent": agent_name, "skills": installed}
  artifact.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return {"installed": installed, "artifact": str(artifact)}
