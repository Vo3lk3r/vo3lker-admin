from __future__ import annotations


def create_visuals(script: dict) -> list[dict]:
  topic = script["topic"]
  return [
    {"scene": 1, "visual": f"Bold title card: {topic}"},
    {"scene": 2, "visual": "Terminal and dashboard b-roll"},
    {"scene": 3, "visual": "Step-by-step framework overlays"},
    {"scene": 4, "visual": "Outcome graph and CTA frame"},
  ]

