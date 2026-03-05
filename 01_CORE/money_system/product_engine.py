from __future__ import annotations


def create_digital_products() -> dict:
  products = [
    {"sku": "ai_ops_pack", "name": "AI Ops Pack", "unit_cost": 9.0},
    {"sku": "growth_playbook", "name": "Growth Playbook", "unit_cost": 5.0},
    {"sku": "exec_templates", "name": "Execution Templates", "unit_cost": 4.0},
  ]
  return {"products": products, "count": len(products)}
