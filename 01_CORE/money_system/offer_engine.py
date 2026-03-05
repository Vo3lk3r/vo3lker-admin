from __future__ import annotations


def create_offers() -> dict:
  offers = [
    {"id": "starter", "name": "Starter", "base_price": 39.0, "type": "subscription"},
    {"id": "scale", "name": "Scale", "base_price": 89.0, "type": "subscription"},
    {"id": "ops_kit", "name": "Ops Kit", "base_price": 24.0, "type": "digital_product"},
  ]
  return {"offers": offers, "count": len(offers)}
