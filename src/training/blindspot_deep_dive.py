import importlib
import inspect
import os
import sys
from pathlib import Path
from typing import Any

# Ensure project root is in path
sys.path.insert(0, os.getcwd())

from src.logging_config import get_logger

logger = get_logger("blindspot_deep_dive")


def get_all_agent_files() -> list[Path]:
    agents_dir = Path("src/agents")
    return list(agents_dir.glob("*.py"))


def analyze_agent_loadability():
    logger.info("--- Analyzing Agent Loadability ---")
    agent_files = get_all_agent_files()
    results = {}

    for agent_file in agent_files:
        if agent_file.name == "__init__.py":
            continue

        module_name = f"src.agents.{agent_file.stem}"
        try:
            module = importlib.import_module(module_name)
            # Find classes that inherit from BaseAgent (if it exists)
            agent_classes = [
                name
                for name, obj in inspect.getmembers(module)
                if inspect.isclass(obj) and obj.__module__ == module_name
            ]
            results[module_name] = {"status": "loadable", "classes": agent_classes}
            logger.info(f"OK: {module_name} loadable. Classes: {agent_classes}")
        except Exception as e:
            results[module_name] = {"status": "error", "error": str(e)}
            logger.error(f"FAIL: {module_name} failed to load: {e}")

    return results


def check_phantom_agents(loadable_results: dict[str, Any]):
    logger.info("--- Checking for Phantom Agents (in code but not in AGENTS.md) ---")
    with open("AGENTS.md", encoding="utf-8") as f:
        agents_md = f.read()

    phantoms = []
    for module_name, data in loadable_results.items():
        if data["status"] == "loadable":
            for cls_name in data["classes"]:
                if cls_name not in agents_md:
                    phantoms.append(f"{module_name}.{cls_name}")

    if phantoms:
        logger.warning(f"Found {len(phantoms)} Phantom Agents:")
        for p in phantoms:
            print(f"  - {p}")
    else:
        logger.info("No Phantom Agents found.")

    return phantoms


def check_orphaned_root_files():
    logger.info("--- Checking for potentially orphaned files in root ---")
    root_files = [f for f in os.listdir(".") if os.path.isfile(f)]
    suspicious = [
        f
        for f in root_files
        if f.endswith((".py", ".ps1", ".sh"))
        and f not in ["setup.py", "manage.py", "main.py"]
        and not f.startswith(".")
    ]

    logger.info(f"Found {len(suspicious)} suspicious root files:")
    for s in suspicious:
        print(f"  - {s}")

    return suspicious


if __name__ == "__main__":
    load_results = analyze_agent_loadability()
    phantoms = check_phantom_agents(load_results)
    orphans = check_orphaned_root_files()

    logger.info("--- Blindspot Analysis Complete ---")
