from __future__ import annotations


def handle_errors(errors: list[str]) -> dict:
  if not errors:
    return {"has_errors": False, "count": 0, "actions": []}
  actions = [f"investigate::{err}" for err in errors[:5]]
  return {"has_errors": True, "count": len(errors), "actions": actions}
