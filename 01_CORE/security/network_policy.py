from __future__ import annotations

from urllib.parse import urlparse


class NetworkPolicy:
  def __init__(self, allow_network: bool = False, allowed_domains: list[str] | None = None) -> None:
    self.allow_network = allow_network
    self.allowed_domains = {x.lower().strip() for x in (allowed_domains or []) if x.strip()}

  def network_policy_control(self, url: str | None) -> tuple[bool, str]:
    if not url:
      return True, "no_network_operation"
    if not self.allow_network:
      return False, "network_disabled"
    host = (urlparse(url).hostname or "").lower().strip()
    if self.allowed_domains and host not in self.allowed_domains:
      return False, f"domain_not_allowed:{host}"
    return True, "network_allowed"
