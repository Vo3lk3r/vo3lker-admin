from __future__ import annotations


def run_campaigns(audiences: dict, experiments: dict) -> dict:
  campaigns = []
  for segment in audiences.get("segments", []):
    campaigns.append(
      {
        "segment": segment,
        "campaign": f"{segment}_campaign",
        "linked_experiment": experiments.get("experiments", ["baseline"])[0],
      }
    )
  return {"campaigns": campaigns, "count": len(campaigns)}
