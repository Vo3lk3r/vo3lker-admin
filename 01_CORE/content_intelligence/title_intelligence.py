from __future__ import annotations


def generate_title_options(topic: str, hook_style: str, count: int = 5) -> list[str]:
  base = [
    f"{topic}: The Operating System Playbook",
    f"I Scaled Faster Using {topic}",
    f"Stop Wasting Time: {topic} in 7 Days",
    f"How Elite Builders Use {topic}",
    f"{topic} Blueprint for High-Output Teams",
  ]
  if hook_style == "listicle":
    base = [
      f"3 {topic} Tactics That Compound Fast",
      f"5 Mistakes Teams Make With {topic}",
      f"7-Day {topic} Sprint Plan",
      f"4 Prompts That Unlock {topic}",
      f"9 Signals Your {topic} Stack Is Broken",
    ]
  return base[:count]
