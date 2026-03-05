from __future__ import annotations


def create_digital_products() -> dict:
  products = [
    {"sku": "course_ai_ops_001", "name": "AI Ops Course", "cost": 12.0},
    {"sku": "template_growth_001", "name": "Growth Template Pack", "cost": 4.0},
    {"sku": "playbook_exec_001", "name": "Execution Playbook", "cost": 6.5},
  ]
  return {"products": products, "count": len(products)}
