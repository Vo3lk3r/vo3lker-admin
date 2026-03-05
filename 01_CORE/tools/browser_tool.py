from __future__ import annotations

import re
from typing import Any
from urllib.request import urlopen


TITLE_RE = re.compile(r"<title>(.*?)</title>", re.IGNORECASE | re.DOTALL)


class BrowserTool:
  def browse(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    if action.strip().lower() not in {"open", "fetch"}:
      raise ValueError("BrowserTool supports actions 'open' or 'fetch'.")
    url = str(payload.get("url", "")).strip()
    if not url:
      raise ValueError("Missing URL.")
    timeout = int(payload.get("timeout_seconds", 10))
    with urlopen(url, timeout=timeout) as resp:
      body = resp.read(60000).decode("utf-8", errors="ignore")
      title_match = TITLE_RE.search(body)
      title = title_match.group(1).strip() if title_match else ""
      return {
        "url": url,
        "status": int(getattr(resp, "status", 200)),
        "title": title,
        "body_preview": body[:500],
      }
