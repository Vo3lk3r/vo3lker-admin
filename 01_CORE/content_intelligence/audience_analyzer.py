from __future__ import annotations


def analyze_audiences(topics: dict, formats: dict) -> dict:
  dominant_format = formats.get("dominant_format", "short_form")
  top_topics = [x["topic"] for x in topics.get("topics", [])[:3]]
  audience = "operators"
  if dominant_format == "long_form":
    audience = "technical leaders"
  elif "market" in top_topics or "strategy" in top_topics:
    audience = "growth teams"
  return {"primary_audience": audience, "topic_focus": top_topics}
