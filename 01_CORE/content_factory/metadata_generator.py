from __future__ import annotations


def generate_metadata(topic: str) -> dict:
  return {
    "title": f"{topic} | VO3LK3R Content Factory",
    "description": (
      f"Tactical breakdown for {topic}. "
      "Built by VO3LK3R content production system."
    ),
    "tags": ["vo3lk3r", "ai", "automation", "operators", topic.lower()],
    "category": "Education",
  }

