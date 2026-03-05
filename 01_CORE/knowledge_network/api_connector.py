from __future__ import annotations

import datetime as dt
import hashlib
import json
from urllib.request import Request, urlopen


def connect_api(url: str, timeout: int = 8) -> dict:
  request = Request(url, headers={"Accept": "application/json", "User-Agent": "VO3LK3R-KnowledgeNetwork/1.0"})
  with urlopen(request, timeout=timeout) as response:  # noqa: S310
    raw = response.read().decode("utf-8", errors="ignore")

  parsed = json.loads(raw)
  normalized = json.dumps(parsed, sort_keys=True)
  digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
  return {
    "id": f"api_{digest}",
    "source": "api",
    "url": url,
    "content": normalized[:15000],
    "collected_at": dt.datetime.now(dt.UTC).isoformat(),
  }
