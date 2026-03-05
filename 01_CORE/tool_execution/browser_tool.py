from __future__ import annotations

from urllib.parse import urlparse


def run_browser_tool(url: str) -> dict:
  parsed = urlparse(url)
  if parsed.scheme not in {"http", "https"}:
    return {"ok": False, "message": "unsupported url scheme"}
  # Non-GUI safe mode: report intent only.
  return {"ok": True, "mode": "safe-preview", "url": url, "host": parsed.hostname}
