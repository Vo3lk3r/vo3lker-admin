from __future__ import annotations

import datetime as dt


def generate_business_ideas() -> dict:
  ideas = [
    {"id": "idea_001", "name": "AI Ops Control Layer", "fit_score": 0.86},
    {"id": "idea_002", "name": "Autonomous Revenue Copilot", "fit_score": 0.81},
    {"id": "idea_003", "name": "Knowledge-to-Execution Platform", "fit_score": 0.88},
  ]
  best = max(ideas, key=lambda x: x["fit_score"])
  return {
    "generated_at": dt.datetime.now(dt.UTC).isoformat(),
    "ideas": ideas,
    "selected_idea": best,
  }
