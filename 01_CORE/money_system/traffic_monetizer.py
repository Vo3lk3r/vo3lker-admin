from __future__ import annotations


def monetize_traffic(raw: dict, pricing: dict) -> dict:
  visitors = int(raw.get("visitors", 0))
  avg_price = 0.0
  offers = pricing.get("offers", [])
  if offers:
    avg_price = sum(float(x.get("final_price", 0.0)) for x in offers) / len(offers)
  value_per_visitor = round(avg_price / 45.0, 3) if visitors > 0 else 0.0
  return {"visitors": visitors, "avg_offer_price": round(avg_price, 2), "value_per_visitor": value_per_visitor}
