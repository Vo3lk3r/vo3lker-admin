from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from agent_code_generator import generate_agent_code
from agent_deployment import deploy_agent
from agent_evolution import improve_agent
from agent_registry import register_agent
from agent_tester import test_agent
from blueprint_generator import generate_blueprint
from memory_setup import setup_memory
from prompt_builder import build_prompt
from skill_installer import install_skills
from tool_loader import load_tools

BASE_DIR = Path(__file__).resolve().parent
FACTORY_LOG = BASE_DIR / "factory.log"


def _log(message: str) -> None:
  ts = dt.datetime.now(dt.UTC).isoformat()
  FACTORY_LOG.parent.mkdir(parents=True, exist_ok=True)
  with FACTORY_LOG.open("a", encoding="utf-8") as handle:
    handle.write(f"{ts} {message}\n")


def build_agent(
  name: str,
  role: str,
  goals: list[str],
  skills: list[str],
  tools: list[str],
) -> dict:
  _log(f"build started for name={name} role={role}")

  generated_dir = BASE_DIR / "generated"
  registry_dir = BASE_DIR / "registry"
  deploy_dir = BASE_DIR / "deploy" / "active_agents"
  memory_dir = BASE_DIR / "memory"
  skills_dir = BASE_DIR / "skills"

  blueprint = generate_blueprint(name=name, role=role, goals=goals)
  prompt = build_prompt(blueprint)
  code_path = generate_agent_code(blueprint, prompt, generated_dir)
  loaded_tools = load_tools(tools)
  installed_skills = install_skills(blueprint["name"], skills, skills_dir)
  memory = setup_memory(blueprint["name"], memory_dir)
  test_report = test_agent(blueprint["name"], code_path, prompt, loaded_tools["enabled"])
  evolved_blueprint = improve_agent(blueprint, test_report)

  record = {
    "blueprint": evolved_blueprint,
    "prompt": prompt,
    "code_path": str(code_path),
    "tools": loaded_tools,
    "skills": installed_skills,
    "memory": memory,
    "test_report": test_report,
  }
  registration = register_agent(registry_dir / "agents_registry.json", record)
  deployment = deploy_agent(blueprint["name"], code_path, deploy_dir)

  result = {
    "status": "ok" if test_report["passed"] else "warning",
    "blueprint": evolved_blueprint,
    "prompt": prompt,
    "tools": loaded_tools,
    "skills": installed_skills,
    "memory": memory,
    "test_report": test_report,
    "registration": registration,
    "deployment": deployment,
  }
  _log(
    "build completed "
    f"agent={blueprint['name']} "
    f"status={result['status']} "
    f"registered={registration['count']}"
  )
  return result


def _parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser(description="VO3LK3R automated agent factory")
  parser.add_argument("--agent", required=True, help="Agent name")
  parser.add_argument("--role", default="generalist", help="Primary role")
  parser.add_argument(
    "--goals",
    default="execute tasks safely,report outcomes clearly",
    help="Comma-separated goals",
  )
  parser.add_argument(
    "--skills",
    default="vo3lkr-trust-guard",
    help="Comma-separated skills to install",
  )
  parser.add_argument(
    "--tools",
    default="shell,filesystem,python,validator",
    help="Comma-separated tools to load",
  )
  parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
  return parser.parse_args()


def _split_csv(value: str) -> list[str]:
  return [item.strip() for item in value.split(",") if item.strip()]


def main() -> None:
  args = _parse_args()
  result = build_agent(
    name=args.agent,
    role=args.role,
    goals=_split_csv(args.goals),
    skills=_split_csv(args.skills),
    tools=_split_csv(args.tools),
  )
  if args.json:
    print(json.dumps(result, indent=2))
  else:
    print(f"status: {result['status']}")
    print(f"agent: {result['blueprint']['name']}")
    print(f"registered_count: {result['registration']['count']}")
    print(f"deployed: {result['deployment']['code']}")
    print(f"log: {FACTORY_LOG}")


if __name__ == "__main__":
  main()
