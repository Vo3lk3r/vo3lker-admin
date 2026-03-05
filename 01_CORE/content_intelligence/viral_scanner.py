from __future__ import annotations

from typing import Any


def _safe_div(numerator: float, denominator: float) -> float:
  if denominator <= 0:
    return 0.0
  return numerator / denominator


def _viral_score(item: dict[str, Any]) -> float:
  views = float(item.get("views", 0))
  likes = float(item.get("likes", 0))
  comments = float(item.get("comments", 0))
  shares = float(item.get("shares", 0))
  watch_time = float(item.get("watch_time_seconds", 0))
  duration = float(item.get("duration_seconds", 0))

  engagement_rate = _safe_div(likes + comments + shares, views)
  share_rate = _safe_div(shares, views)
  retention = min(1.0, _safe_div(watch_time, duration))

  return round(
    (engagement_rate * 0.45) + (share_rate * 0.25) + (retention * 0.30),
    4,
  )


def analyze_viral_content(content_items: list[dict[str, Any]]) -> dict[str, Any]:
  scored: list[dict[str, Any]] = []
  for item in content_items:
    score = _viral_score(item)
    scored.append(
      {
        "title": item.get("title", "untitled"),
        "platform": item.get("platform", "unknown"),
        "viral_score": score,
      }
    )

  ranked = sorted(scored, key=lambda x: x["viral_score"], reverse=True)
  avg = round(sum(x["viral_score"] for x in ranked) / len(ranked), 4) if ranked else 0.0
  return {
    "average_viral_score": avg,
    "top_content": ranked[:3],
    "all_scores": ranked,
  }
