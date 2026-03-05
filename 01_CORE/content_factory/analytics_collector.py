from __future__ import annotations


def collect_analytics(upload_result: dict) -> dict:
  content_id = upload_result.get("content_id", "unknown")
  # Deterministic mock analytics for local testing.
  return {
    "content_id": content_id,
    "views": 1200,
    "likes": 96,
    "comments": 14,
    "shares": 22,
    "watch_time_seconds_avg": 38,
    "engagement_rate": 0.11,
  }

