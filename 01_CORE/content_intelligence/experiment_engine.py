from __future__ import annotations


def build_experiment_plan(
  topic: str,
  titles: list[str],
  thumbnail_concepts: list[dict],
  format_plan: dict,
) -> dict:
  best_platform = format_plan.get("best_platform", "youtube")
  tests = [
    {
      "name": "Title A/B",
      "hypothesis": f"Problem-first titles increase click-through for {topic}",
      "variants": titles[:2],
      "success_metric": "ctr",
    },
    {
      "name": "Thumbnail Concept A/B",
      "hypothesis": "Operator-action visuals increase conversion from impression to view",
      "variants": [c.get("concept") for c in thumbnail_concepts[:2]],
      "success_metric": "view_rate",
    },
    {
      "name": "Format Length Test",
      "hypothesis": "Short format retains more viewers on discovery-heavy channels",
      "variants": ["short", "long"],
      "success_metric": "average_retention",
    },
  ]
  return {
    "platform": best_platform,
    "experiments": tests,
    "execution_window_days": 7,
  }
