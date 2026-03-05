from __future__ import annotations


def optimize_pricing(offers_state: dict, demand_index: float = 1.0) -> dict:
  priced = []
  for offer in offers_state.get("offers", []):
    factor = 1.0
    if demand_index > 1.1:
      factor = 1.08
    elif demand_index < 0.9:
      factor = 0.95
    final_price = round(float(offer["base_price"]) * factor, 2)
    priced.append({**offer, "final_price": final_price})
  return {"offers": priced, "demand_index": demand_index}
