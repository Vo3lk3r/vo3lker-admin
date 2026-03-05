from __future__ import annotations

import json
from typing import Any
from urllib.request import Request, urlopen


class APITool:
  def connect_external_apis(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    action_key = action.strip().lower()
    if action_key not in {"get", "post"}:
      raise ValueError("APITool supports actions 'get' and 'post'.")
    url = str(payload.get("url", "")).strip()
    if not url:
      raise ValueError("Missing API URL.")
    timeout = int(payload.get("timeout_seconds", 15))
    headers = dict(payload.get("headers", {}))
    body = payload.get("json")

    if action_key == "post":
      raw = json.dumps(body or {}).encode("utf-8")
      req = Request(url, data=raw, headers={"Content-Type": "application/json", **headers}, method="POST")
    else:
      req = Request(url, headers=headers, method="GET")

    with urlopen(req, timeout=timeout) as resp:
      text = resp.read(100000).decode("utf-8", errors="ignore")
      try:
        parsed = json.loads(text)
      except json.JSONDecodeError:
        parsed = text
      return {"url": url, "status": int(getattr(resp, "status", 200)), "data": parsed}
