from __future__ import annotations

import base64
import json
from pathlib import Path


class SecretVault:
  def __init__(self, vault_path: Path) -> None:
    self.vault_path = vault_path
    self.vault_path.parent.mkdir(parents=True, exist_ok=True)
    if not self.vault_path.exists():
      self.vault_path.write_text("{}", encoding="utf-8")

  def _load(self) -> dict:
    return json.loads(self.vault_path.read_text(encoding="utf-8"))

  def _save(self, data: dict) -> None:
    self.vault_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

  def protect_secret(self, key: str, value: str) -> dict:
    data = self._load()
    encoded = base64.b64encode(value.encode("utf-8")).decode("ascii")
    data[key] = encoded
    self._save(data)
    return {"stored": True, "key": key}

  def reveal_secret(self, key: str) -> str | None:
    data = self._load()
    encoded = data.get(key)
    if not encoded:
      return None
    return base64.b64decode(encoded.encode("ascii")).decode("utf-8")
