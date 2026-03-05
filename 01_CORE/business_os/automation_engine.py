from __future__ import annotations


def automate_workflows(decisions: dict, risk_state: dict) -> dict:
  actions = []
  blocked = []
  gate = risk_state.get("requires_approval_gate", False)
  for decision in decisions.get("decisions", []):
    if gate and "scale" in decision:
      blocked.append(decision)
    else:
      actions.append(f"execute::{decision}")
  return {"executed": actions, "blocked": blocked, "count_executed": len(actions)}
