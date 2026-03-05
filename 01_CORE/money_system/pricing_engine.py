from __future__ import annotations


def optimize_pricing(offers_state: dict, demand_factor: float = 1.0) -> dict:
  priced = []
  for offer in offers_state.get("offers", []):
    factor = 1.0
    if demand_factor > 1.1:
      factor = 1.07
    elif demand_factor < 0.9:
      factor = 0.94
    priced.append({**offer, "final_price": round(float(offer["base_price"]) * factor, 2)})
  return {"offers": priced, "demand_factor": demand_factor}
