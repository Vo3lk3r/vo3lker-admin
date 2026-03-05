from __future__ import annotations


def detect_viral_loops(raw: dict) -> dict:
  referrals = int(raw.get("referrals", 0))
  sessions = max(1, int(raw.get("sessions", 0)))
  k_factor = round(referrals / sessions, 3)
  state = "active" if k_factor >= 0.12 else "weak"
  return {"k_factor": k_factor, "loop_state": state}
