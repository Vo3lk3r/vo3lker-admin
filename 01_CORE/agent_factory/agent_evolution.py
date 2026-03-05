from __future__ import annotations

import copy


def improve_agent(blueprint: dict, test_report: dict) -> dict:
  evolved = copy.deepcopy(blueprint)
  evolved["version"] = int(evolved.get("version", 1)) + 1
  if test_report.get("passed"):
    evolved["improvement"] = "stability tuning applied"
  else:
    evolved["improvement"] = "added safeguards for failed checks"
    evolved["goals"] = evolved.get("goals", []) + ["resolve test findings before redeploy"]
  return evolved
