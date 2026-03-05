from __future__ import annotations


def analyze_root_causes(anomalies: dict, logs: list[str]) -> dict:
  if anomalies.get("count", 0) == 0:
    return {"status": "clear", "root_causes": []}
  causes = []
  joined = " ".join(logs[-30:]).lower()
  for item in anomalies.get("items", []):
    if "log" in item and "error" in joined:
      causes.append({"anomaly": item, "cause": "error_spike_detected"})
    elif "agent" in item:
      causes.append({"anomaly": item, "cause": "agent_runtime_not_initialized"})
    else:
      causes.append({"anomaly": item, "cause": "capacity_or_signal_issue"})
  return {"status": "investigate", "root_causes": causes}
