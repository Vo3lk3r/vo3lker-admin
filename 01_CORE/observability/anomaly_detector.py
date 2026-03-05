from __future__ import annotations


def detect_anomalies(metrics: dict, workflow_state: dict, agent_state: dict) -> dict:
  anomalies = []
  if int(metrics.get("log_files", 0)) > 500:
    anomalies.append("high_log_volume")
  if int(workflow_state.get("workflow_python_files", 0)) < 5:
    anomalies.append("low_workflow_signal")
  if int(agent_state.get("agent_modules_detected", 0)) < 1:
    anomalies.append("agent_stack_missing")
  return {"count": len(anomalies), "items": anomalies}
