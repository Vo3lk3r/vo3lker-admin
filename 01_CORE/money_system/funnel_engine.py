from __future__ import annotations


def manage_funnels(pricing_state: dict) -> dict:
  funnels = []
  for offer in pricing_state.get("offers", []):
    funnel_name = "webinar_checkout" if offer.get("type") == "subscription" else "lead_checkout"
    funnels.append({"offer_id": offer["id"], "funnel": funnel_name, "status": "active"})
  return {"funnels": funnels, "count": len(funnels)}
