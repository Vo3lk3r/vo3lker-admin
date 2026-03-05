from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable, DefaultDict, List


EventCallback = Callable[[str, Any], None]


class EventBridge:
    def __init__(self) -> None:
        self._subscribers: DefaultDict[str, List[EventCallback]] = defaultdict(list)

    def subscribe(self, event_name: str, callback: EventCallback) -> None:
        if not callable(callback):
            raise TypeError("Event callback must be callable.")
        self._subscribers[event_name].append(callback)

    def emit(self, event_name: str, payload: Any) -> None:
        for callback in self._subscribers.get(event_name, []):
            callback(event_name, payload)
