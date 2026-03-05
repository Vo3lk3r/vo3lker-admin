from __future__ import annotations


TARGET_TOPICS = {"automation", "strategy", "agents", "reliability", "telemetry", "security"}


def find_content_gaps(topics: dict) -> dict:
  discovered = {x["topic"] for x in topics.get("topics", [])}
  missing = sorted(TARGET_TOPICS - discovered)
  return {"gap_count": len(missing), "missing_topics": missing}
