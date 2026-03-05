from __future__ import annotations

from typing import Iterable

from event_registry import Event


class EventReplay:
    @staticmethod
    def filter_events(events: Iterable[Event], name: str | None = None, source: str | None = None):
        for event in events:
            if name is not None and event.name != name:
                continue
            if source is not None and event.source != source:
                continue
            yield event
