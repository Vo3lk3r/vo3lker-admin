from __future__ import annotations


def build_architecture_map(scan_state: dict, dep_state: dict) -> dict:
  modules = scan_state.get("modules", [])
  layers = {"core": [], "intelligence": [], "growth_revenue": [], "governance": [], "other": []}
  for module in modules:
    name = module["name"].lower()
    if any(x in name for x in ("orchestrator", "control_center", "business_os")):
      layers["core"].append(module["name"])
    elif any(x in name for x in ("knowledge", "market", "content", "system_map")):
      layers["intelligence"].append(module["name"])
    elif any(x in name for x in ("growth", "revenue", "money", "distribution")):
      layers["growth_revenue"].append(module["name"])
    elif any(x in name for x in ("trust", "guardian", "governor", "security", "meta")):
      layers["governance"].append(module["name"])
    else:
      layers["other"].append(module["name"])
  return {"layers": layers, "dependency_count": dep_state.get("count", 0)}
