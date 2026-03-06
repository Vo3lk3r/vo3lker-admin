from __future__ import annotations

import heapq
import itertools
from typing import List, Optional, Tuple

try:
    from .command_handler import CommandRequest
except ImportError:
    from command_handler import CommandRequest


class QueueManager:
    def __init__(self) -> None:
        self._queue: List[Tuple[int, int, CommandRequest]] = []
        self._counter = itertools.count()

    def enqueue(self, request: CommandRequest) -> None:
        order = next(self._counter)
        heapq.heappush(self._queue, (request.priority, order, request))

    def dequeue(self) -> Optional[CommandRequest]:
        if not self._queue:
            return None
        _, _, request = heapq.heappop(self._queue)
        return request

    def size(self) -> int:
        return len(self._queue)

    def is_empty(self) -> bool:
        return not self._queue
