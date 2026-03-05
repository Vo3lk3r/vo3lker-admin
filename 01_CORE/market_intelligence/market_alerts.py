from __future__ import annotations

import datetime as dt
import json
from pathlib import Path


def send_alerts(alert_path: Path, insight: dict, signal: dict) -> dict:
  alert_path.parent.mkdir(parents=True, exist_ok=True)
  level = "info"
  if signal.get("signal") == "bullish":
    level = "high"
  elif signal.get("signal") == "bearish":
    level = "warning"

  payload = {
    "timestamp": dt.datetime.now(dt.UTC).isoformat(),
    "level": level,
    "message": insight.get("narrative", "market update"),
    "priority": insight.get("priority", "normal"),
  }
  alert_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  return payload
