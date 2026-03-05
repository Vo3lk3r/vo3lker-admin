from __future__ import annotations

import datetime as dt


def generate_content_briefs(trends: dict, audience: dict, gaps: dict) -> dict:
  missing = gaps.get("missing_topics", [])
  briefs = []
  for topic in missing[:5]:
    briefs.append(
      {
        "title": f"{topic.title()} Playbook For {audience.get('primary_audience', 'teams')}",
        "hook": f"What breaks first when {topic} is ignored?",
        "format": "long_form" if trends.get("direction") == "rising" else "short_form",
      }
    )
  if not briefs:
    briefs.append(
      {
        "title": "Optimization Update Brief",
        "hook": "What changed this week and why it matters now.",
        "format": "short_form",
      }
    )
  return {"generated_at": dt.datetime.now(dt.UTC).isoformat(), "briefs": briefs}
