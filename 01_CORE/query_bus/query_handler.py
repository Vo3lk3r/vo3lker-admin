from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional


@dataclass(slots=True)
class QueryRequest:
    name: str
    params: Dict[str, Any] = field(default_factory=dict)
    caller: str = "system"
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(slots=True)
class QueryResult:
    success: bool
    query: str
    data: Any = None
    error: Optional[str] = None
    cache_hit: bool = False
    correlation_id: Optional[str] = None
    processed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "query": self.query,
            "data": self.data,
            "error": self.error,
            "cache_hit": self.cache_hit,
            "correlation_id": self.correlation_id,
            "processed_at": self.processed_at.isoformat(),
        }


QueryHandler = Callable[[QueryRequest], Any]
