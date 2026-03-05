from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional


@dataclass(slots=True)
class Event:
    name: str
    payload: Dict[str, Any] = field(default_factory=dict)
    source: str = "system"
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "payload": self.payload,
            "source": self.source,
            "correlation_id": self.correlation_id,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
        }


class EventRegistry:
    def __init__(self) -> None:
        self._routes: Dict[str, str] = {}

    def register_route(self, event_name: str, topic: str) -> None:
        if not event_name:
            raise ValueError("Event name cannot be empty.")
        if not topic:
            raise ValueError("Topic cannot be empty.")
        self._routes[event_name] = topic

    def resolve_topic(self, event_name: str) -> str:
        return self._routes.get(event_name, "default")
