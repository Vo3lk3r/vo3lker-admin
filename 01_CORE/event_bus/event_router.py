from __future__ import annotations

from event_registry import Event, EventRegistry


class EventRouter:
    def __init__(self, registry: EventRegistry) -> None:
        self._registry = registry

    def route(self, event: Event) -> str:
        return self._registry.resolve_topic(event.name)
