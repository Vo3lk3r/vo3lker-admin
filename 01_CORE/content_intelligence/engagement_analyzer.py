from __future__ import annotations


def analyze_engagement(contents: list[dict]) -> dict:
  scores = []
  for item in contents:
    text = item.get("content", "")
    length_score = min(100, len(text) // 120)
    density_score = min(100, len(set(text.split())) // 8)
    scores.append(min(100, int((length_score * 0.6) + (density_score * 0.4))))
  avg = round(sum(scores) / len(scores), 2) if scores else 0.0
  return {"average_engagement_score": avg, "per_item_scores": scores}
