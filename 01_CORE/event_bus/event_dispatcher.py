from __future__ import annotations

from typing import Dict

from event_registry import Event
from subscriber_manager import SubscriberManager


class EventDispatcher:
    def __init__(self, subscribers: SubscriberManager) -> None:
        self._subscribers = subscribers

    def dispatch(self, topic: str, event: Event) -> Dict[str, int]:
        delivered = 0
        failed = 0
        for subscriber in self._subscribers.get_subscribers(topic):
            try:
                subscriber(event)
                delivered += 1
            except Exception:
                failed += 1
        return {"delivered": delivered, "failed": failed}
