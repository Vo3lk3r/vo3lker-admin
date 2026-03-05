from __future__ import annotations

from pathlib import Path


def test_agent(agent_name: str, code_path: Path, prompt: str, tools_enabled: list[str]) -> dict:
  findings: list[str] = []
  if not code_path.exists():
    findings.append("generated code file is missing")
  else:
    source = code_path.read_text(encoding="utf-8", errors="ignore")
    if "def run(" not in source:
      findings.append("generated code does not expose run(task)")
  if len(prompt.strip()) < 40:
    findings.append("prompt content too short")
  if not tools_enabled:
    findings.append("no tools enabled")

  return {
    "agent": agent_name,
    "passed": len(findings) == 0,
    "findings": findings,
  }
