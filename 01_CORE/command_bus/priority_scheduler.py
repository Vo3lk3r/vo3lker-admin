from __future__ import annotations

from typing import Optional

try:
    from .command_handler import CommandRequest
    from .queue_manager import QueueManager
except ImportError:
    from command_handler import CommandRequest
    from queue_manager import QueueManager


class PriorityScheduler:
    def __init__(self, queue_manager: QueueManager) -> None:
        self._queue_manager = queue_manager

    def submit(self, request: CommandRequest) -> None:
        self._queue_manager.enqueue(request)

    def next_command(self) -> Optional[CommandRequest]:
        return self._queue_manager.dequeue()

    def pending_count(self) -> int:
        return self._queue_manager.size()
