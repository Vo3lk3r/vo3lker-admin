from __future__ import annotations

import datetime as dt
import re


def parse_request(raw_request: str) -> dict:
  text = raw_request.strip()
  tokens = [x.lower() for x in re.findall(r"[a-zA-Z0-9_]+", text)]
  intent = "general"
  if any(k in tokens for k in ("build", "create", "generate")):
    intent = "build"
  elif any(k in tokens for k in ("analyze", "review", "inspect")):
    intent = "analyze"
  elif any(k in tokens for k in ("deploy", "run", "execute")):
    intent = "execute"
  return {
    "raw": text,
    "intent": intent,
    "tokens": tokens,
    "parsed_at": dt.datetime.now(dt.UTC).isoformat(),
  }
