from __future__ import annotations


def build_prompt(blueprint: dict) -> str:
  goals = "\n".join(f"- {goal}" for goal in blueprint.get("goals", []))
  return (
    f"You are {blueprint['name']}.\n"
    f"Role: {blueprint['role']}.\n"
    "Operational requirements:\n"
    "- Stay within workspace boundaries.\n"
    "- Prefer safe and reversible actions.\n"
    "- Provide concise status updates and explicit outcomes.\n"
    "Goals:\n"
    f"{goals}\n"
  )
