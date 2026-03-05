from __future__ import annotations

from urllib.parse import urlparse


BLOCKED_HOSTS = {"0.0.0.0", "localhost", "169.254.169.254"}
ALLOWED_SCHEMES = {"https"}


def restrict_network_access(url: str) -> dict:
  parsed = urlparse(url)
  host = (parsed.hostname or "").lower()
  scheme = (parsed.scheme or "").lower()
  if not host or not scheme:
    return {"allowed": False, "reason": "invalid_url", "url": url}
  if scheme not in ALLOWED_SCHEMES:
    return {"allowed": False, "reason": "scheme_blocked", "url": url, "scheme": scheme}
  if host in BLOCKED_HOSTS or host.startswith("127."):
    return {"allowed": False, "reason": "host_blocked", "url": url, "host": host}
  return {"allowed": True, "reason": "allowed", "url": url, "host": host}
