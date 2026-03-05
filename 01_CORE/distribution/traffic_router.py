from __future__ import annotations


def route_traffic_to_funnels(amplification: dict) -> dict:
  routes = []
  for play in amplification.get("plays", []):
    channel = play.get("channel")
    if channel in {"blog", "newsletter"}:
      funnel = "education_funnel"
    else:
      funnel = "acquisition_funnel"
    routes.append({"channel": channel, "funnel": funnel, "status": "routed"})
  return {"routes": routes, "count": len(routes)}
