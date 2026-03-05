from __future__ import annotations

import datetime as dt


def schedule_publishing(channels: list[dict], base_minutes: int = 15) -> dict:
  now = dt.datetime.now(dt.UTC)
  slots = []
  for idx, channel in enumerate(sorted(channels, key=lambda x: x["priority"])):
    if not channel.get("enabled"):
      continue
    run_at = now + dt.timedelta(minutes=(idx + 1) * base_minutes)
    slots.append({"channel": channel["name"], "scheduled_at": run_at.isoformat()})
  return {"count": len(slots), "slots": slots}
