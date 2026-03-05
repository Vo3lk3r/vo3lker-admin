from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen


def _fetch_text(url: str, timeout: int = 8) -> str:
  req = Request(url, headers={"User-Agent": "VO3LK3R-ContentIntelligence/1.0"})
  with urlopen(req, timeout=timeout) as response:  # noqa: S310
    raw = response.read().decode("utf-8", errors="ignore")
  return " ".join(raw.replace("\n", " ").split())[:12000]


def scan_internet_content(seed_urls: list[str] | None = None) -> list[dict]:
  urls = seed_urls or [
    "https://example.com",
    "https://www.iana.org/domains/reserved",
  ]
  scanned: list[dict] = []
  for url in urls:
    try:
      content = _fetch_text(url)
      status = "ok"
    except Exception as exc:  # noqa: BLE001
      content = f"fallback content for {url}: {exc}"
      status = "fallback"
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]
    scanned.append(
      {
        "id": f"content_{digest}",
        "url": url,
        "status": status,
        "content": content,
        "scanned_at": dt.datetime.now(dt.UTC).isoformat(),
      }
    )
  return scanned


def persist_scanned_content(path: Path, rows: list[dict]) -> Path:
  path.parent.mkdir(parents=True, exist_ok=True)
  import json

  data = []
  if path.exists():
    data = json.loads(path.read_text(encoding="utf-8"))
  data.extend(rows)
  path.write_text(json.dumps(data, indent=2), encoding="utf-8")
  return path
