from __future__ import annotations


def manage_channels() -> dict:
  channels = [
    {"name": "blog", "enabled": True, "priority": 1},
    {"name": "linkedin", "enabled": True, "priority": 2},
    {"name": "x", "enabled": True, "priority": 3},
    {"name": "newsletter", "enabled": True, "priority": 2},
  ]
  active = [c for c in channels if c["enabled"]]
  return {"channels": channels, "active_count": len(active)}
