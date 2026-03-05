from __future__ import annotations


def analyze_distribution_performance(upload_state: dict, routing: dict, amplification: dict) -> dict:
  queued = upload_state.get("queued_uploads", 0)
  routed = routing.get("count", 0)
  boosted = amplification.get("amplification_actions", 0)
  throughput = round((queued * 0.4) + (routed * 0.35) + (boosted * 0.25), 2)
  return {
    "queued_uploads": queued,
    "routed_actions": routed,
    "boost_actions": boosted,
    "throughput_score": throughput,
    "health": "good" if throughput >= 3 else "normal",
  }
