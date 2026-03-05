from __future__ import annotations


def manage_funnels(pricing_state: dict) -> dict:
  offers = pricing_state.get("offers", [])
  funnels = []
  for offer in offers:
    if offer.get("type") == "subscription":
      funnel = "webinar_to_checkout"
    else:
      funnel = "lead_magnet_to_checkout"
    funnels.append({"offer_id": offer["id"], "funnel": funnel, "status": "active"})
  return {"funnels": funnels, "count": len(funnels)}
