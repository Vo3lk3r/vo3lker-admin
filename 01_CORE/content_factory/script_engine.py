from __future__ import annotations


def generate_scripts(topics: list[str], audience: str = "builders") -> list[dict]:
  scripts: list[dict] = []
  for topic in topics:
    scripts.append(
      {
        "topic": topic,
        "hook": f"{topic} will change how {audience} execute.",
        "body": [
          "Current workflows leak speed and quality.",
          "Use a planner, guard, executor, and verifier loop.",
          "Track metrics daily and iterate every seven days.",
        ],
        "cta": "Follow for the next tactical breakdown.",
      }
    )
  return scripts

