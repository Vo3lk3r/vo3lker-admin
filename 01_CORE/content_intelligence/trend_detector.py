from __future__ import annotations


def detect_trends(topics: dict, engagement: dict) -> dict:
  top = topics.get("topics", [])[:5]
  rising = [t["topic"] for t in top if t.get("count", 0) >= 2]
  momentum = engagement.get("average_engagement_score", 0.0)
  direction = "rising" if momentum >= 45 else "flat"
  return {"direction": direction, "rising_topics": rising, "momentum": momentum}
