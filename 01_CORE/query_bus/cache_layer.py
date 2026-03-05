from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple


class CacheLayer:
    def __init__(self, default_ttl_seconds: int = 60) -> None:
        self._default_ttl = default_ttl_seconds
        self._cache: Dict[str, Tuple[datetime, Any]] = {}

    @staticmethod
    def build_key(name: str, params: Dict[str, Any], caller: str) -> str:
        encoded = json.dumps(params, sort_keys=True, default=str)
        return f"{caller}:{name}:{encoded}"

    def get(self, key: str) -> Optional[Any]:
        entry = self._cache.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if datetime.now(timezone.utc) > expires_at:
            self._cache.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        ttl = self._default_ttl if ttl_seconds is None else max(1, ttl_seconds)
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl)
        self._cache[key] = (expires_at, value)
