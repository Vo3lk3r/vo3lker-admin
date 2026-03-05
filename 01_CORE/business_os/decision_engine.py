from __future__ import annotations


def make_decisions(process_state: dict, risk_state: dict) -> dict:
  decisions = []
  if process_state.get("process_health") != "good":
    decisions.append("stabilize strategy feed pipeline")
  if risk_state.get("risk_level") == "high":
    decisions.append("reduce risky automation scope")
  if not decisions:
    decisions.append("scale automation and growth initiatives")
  return {"decisions": decisions, "count": len(decisions)}
