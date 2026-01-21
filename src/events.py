from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass
class Event:
    name: str
    data: Any = None
    source: str = "unknown"
    timestamp: str = ""


class EventBus:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self.listeners = {}

    def publish(self, event: Event):
        pass

    def subscribe(self, event_name: str, callback: Callable):
        pass
