from __future__ import annotations


def create_offers() -> dict:
  offers = [
    {"id": "core_plan", "name": "Core Plan", "base_price": 49.0, "type": "subscription"},
    {"id": "pro_plan", "name": "Pro Plan", "base_price": 99.0, "type": "subscription"},
    {"id": "ops_playbook", "name": "Ops Playbook", "base_price": 29.0, "type": "digital_product"},
  ]
  return {"offers": offers, "count": len(offers)}
