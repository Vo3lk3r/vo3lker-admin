from __future__ import annotations

import datetime as dt
import hashlib
import re
from urllib.request import Request, urlopen


TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(text: str) -> str:
  no_tags = TAG_RE.sub(" ", text)
  return " ".join(no_tags.split())


def collect_web_data(url: str, timeout: int = 8) -> dict:
  request = Request(url, headers={"User-Agent": "VO3LK3R-KnowledgeNetwork/1.0"})
  with urlopen(request, timeout=timeout) as response:  # noqa: S310
    raw = response.read().decode("utf-8", errors="ignore")
  cleaned = _strip_html(raw)
  digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
  return {
    "id": f"web_{digest}",
    "source": "web",
    "url": url,
    "content": cleaned[:15000],
    "collected_at": dt.datetime.now(dt.UTC).isoformat(),
  }
