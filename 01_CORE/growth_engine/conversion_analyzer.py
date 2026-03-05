from __future__ import annotations


def analyze_conversions(raw: dict) -> dict:
  sessions = max(1, int(raw.get("sessions", 0)))
  signups = int(raw.get("signups", 0))
  purchases = int(raw.get("purchases", 0))
  signup_rate = round((signups / sessions) * 100, 2)
  purchase_rate = round((purchases / sessions) * 100, 2)
  return {
    "signups": signups,
    "purchases": purchases,
    "signup_rate": signup_rate,
    "purchase_rate": purchase_rate,
  }
