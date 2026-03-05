from __future__ import annotations


def generate_thumbnail_concepts(topic: str, hook_style: str, count: int = 3) -> list[dict]:
  concepts = [
    {
      "concept": "Before vs After Dashboard",
      "visual": f"Split-screen showing old workflow vs {topic} control center",
      "text_overlay": "OLD WAY / NEW STACK",
    },
    {
      "concept": "Operator Command Moment",
      "visual": "Close shot of terminal + metrics spike",
      "text_overlay": f"{topic.upper()} LIVE",
    },
    {
      "concept": "Performance Jump",
      "visual": "Graph trending up with time saved callout",
      "text_overlay": "+3X OUTPUT",
    },
  ]
  if hook_style == "personal_story":
    concepts[0]["text_overlay"] = "MY 7-DAY SWITCH"
  return concepts[:count]
