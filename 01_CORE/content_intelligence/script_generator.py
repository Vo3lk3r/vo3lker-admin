from __future__ import annotations

from story_structure import build_story_structure


def generate_script(
  topic: str,
  platform: str = "youtube",
  hook_style: str = "bold_claim",
  audience: str = "builders",
) -> dict:
  format_type = "short" if platform in {"tiktok", "instagram_reel", "youtube_shorts"} else "long"
  structure = build_story_structure(topic=topic, format_type=format_type)

  opening = {
    "how_to": f"How to deploy {topic} without adding headcount.",
    "personal_story": f"I rebuilt my workflow around {topic} and this changed everything.",
    "listicle": f"3 moves to win faster with {topic}.",
    "bold_claim": f"{topic} will replace how {audience} execute in the next 12 months.",
  }.get(hook_style, f"{topic} changes execution speed permanently.")

  lines = [
    opening,
    f"Most teams are still shipping with outdated loops around {topic}.",
    "I will break down the exact framework and where it compounds.",
    "Steal this process and run it for seven days before changing anything.",
  ]
  return {
    "topic": topic,
    "platform": platform,
    "hook_style": hook_style,
    "structure": structure,
    "script_lines": lines,
  }
