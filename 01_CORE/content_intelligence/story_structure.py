from __future__ import annotations


def build_story_structure(topic: str, format_type: str = "short") -> dict:
  if format_type in {"short", "reel", "tiktok"}:
    return {
      "format": format_type,
      "sections": [
        {"name": "hook", "duration_seconds": 5, "goal": f"Create urgency around {topic}"},
        {"name": "problem", "duration_seconds": 8, "goal": "Show current pain clearly"},
        {"name": "solution", "duration_seconds": 20, "goal": "Deliver fast framework"},
        {"name": "proof", "duration_seconds": 12, "goal": "Provide measurable outcome"},
        {"name": "cta", "duration_seconds": 5, "goal": "Tell viewer next action"},
      ],
    }
  return {
    "format": format_type,
    "sections": [
      {"name": "hook", "duration_seconds": 20, "goal": f"Open tension around {topic}"},
      {"name": "context", "duration_seconds": 40, "goal": "Define why this matters now"},
      {"name": "breakdown", "duration_seconds": 180, "goal": "Teach actionable system"},
      {"name": "example", "duration_seconds": 90, "goal": "Demonstrate real execution"},
      {"name": "cta", "duration_seconds": 20, "goal": "Drive follow-on conversion"},
    ],
  }
