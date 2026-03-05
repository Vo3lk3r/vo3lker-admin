from __future__ import annotations


def run_experiments(funnel: dict) -> dict:
  bottleneck = funnel.get("bottleneck", "activation")
  if bottleneck == "acquisition_to_signup":
    experiments = ["test landing hero", "reduce form fields", "improve CTA contrast"]
  elif bottleneck == "signup_to_purchase":
    experiments = ["pricing page variant", "checkout simplification", "trust proof placement"]
  else:
    experiments = ["onboarding sequence test", "activation checklist test"]
  return {"count": len(experiments), "experiments": experiments}
