from __future__ import annotations


def evaluate_results(execution: dict) -> dict:
  failed = [r for r in execution.get("results", []) if r.get("status") != "success"]
  success = [r for r in execution.get("results", []) if r.get("status") == "success"]
  score = round((len(success) / max(1, len(execution.get("results", [])))) * 100, 2)
  return {"success_count": len(success), "failed_count": len(failed), "score": score, "failed": failed}
