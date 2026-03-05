from __future__ import annotations

from collections import defaultdict
from typing import Any


def optimize_formats(
  content_items: list[dict[str, Any]],
  performance: dict[str, Any] | None = None,
  viral: dict[str, Any] | None = None,
) -> dict[str, Any]:
  platform_scores: dict[str, float] = defaultdict(float)
  platform_counts: dict[str, int] = defaultdict(int)

  for item in content_items:
    platform = str(item.get("platform", "unknown"))
    views = float(item.get("views", 0))
    shares = float(item.get("shares", 0))
    likes = float(item.get("likes", 0))
    score = (views * 0.5) + (shares * 4.0) + (likes * 1.5)
    platform_scores[platform] += score
    platform_counts[platform] += 1

  normalized = []
  for platform, total in platform_scores.items():
    avg = total / max(platform_counts[platform], 1)
    normalized.append({"platform": platform, "score": round(avg, 2)})
  normalized.sort(key=lambda x: x["score"], reverse=True)

  best_platform = normalized[0]["platform"] if normalized else "youtube"
  recommended_duration = "20-35s" if best_platform in {"tiktok", "instagram"} else "3-6min"
  return {
    "best_platform": best_platform,
    "recommended_duration": recommended_duration,
    "platform_rankings": normalized,
    "inputs_used": {
      "performance_summary": performance.get("summary") if performance else None,
      "viral_average": viral.get("average_viral_score") if viral else None,
    },
  }
