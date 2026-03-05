from __future__ import annotations

from collections import deque
from typing import Deque, Optional

from event_registry import Event


class EventQueue:
    def __init__(self) -> None:
        self._queue: Deque[Event] = deque()

    def push(self, event: Event) -> None:
        self._queue.append(event)

    def pop(self) -> Optional[Event]:
        if not self._queue:
            return None
        return self._queue.popleft()

    def size(self) -> int:
        return len(self._queue)

    def is_empty(self) -> bool:
        return not self._queue
