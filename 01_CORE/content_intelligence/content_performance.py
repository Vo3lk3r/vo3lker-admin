from __future__ import annotations

from typing import Any


def _safe_div(a: float, b: float) -> float:
  if b <= 0:
    return 0.0
  return a / b


def track_performance(content_items: list[dict[str, Any]]) -> dict[str, Any]:
  views = sum(float(i.get("views", 0)) for i in content_items)
  likes = sum(float(i.get("likes", 0)) for i in content_items)
  comments = sum(float(i.get("comments", 0)) for i in content_items)
  shares = sum(float(i.get("shares", 0)) for i in content_items)
  avg_retention = 0.0

  if content_items:
    total_retention = 0.0
    for item in content_items:
      total_retention += min(
        1.0,
        _safe_div(float(item.get("watch_time_seconds", 0)), float(item.get("duration_seconds", 0))),
      )
    avg_retention = total_retention / len(content_items)

  engagement_rate = _safe_div(likes + comments + shares, max(views, 1.0))
  return {
    "summary": {
      "total_views": int(views),
      "total_likes": int(likes),
      "total_comments": int(comments),
      "total_shares": int(shares),
      "engagement_rate": round(engagement_rate, 4),
      "average_retention": round(avg_retention, 4),
    }
  }
