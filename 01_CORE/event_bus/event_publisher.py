from __future__ import annotations

from event_registry import Event
from event_queue import EventQueue


class EventPublisher:
    def __init__(self, queue: EventQueue) -> None:
        self._queue = queue

    def publish(self, event: Event) -> None:
        self._queue.push(event)
