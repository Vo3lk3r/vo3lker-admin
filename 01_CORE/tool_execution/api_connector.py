from __future__ import annotations

import json
from urllib.request import Request, urlopen


def call_api(url: str, method: str = "GET", payload: dict | None = None, timeout: int = 10) -> dict:
  if url.startswith("mock://"):
    return {"ok": True, "mock": True, "url": url, "method": method, "payload": payload or {}}

  data = None
  headers = {"Accept": "application/json"}
  if payload is not None:
    data = json.dumps(payload).encode("utf-8")
    headers["Content-Type"] = "application/json"
  req = Request(url, data=data, method=method.upper(), headers=headers)
  with urlopen(req, timeout=timeout) as resp:  # noqa: S310
    body = resp.read().decode("utf-8", errors="ignore")
  return {"ok": True, "status": 200, "body": body[:5000]}
