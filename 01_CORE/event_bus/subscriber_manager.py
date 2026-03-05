from __future__ import annotations

from collections import defaultdict
from typing import Callable, DefaultDict, List

from event_registry import Event


Subscriber = Callable[[Event], None]


class SubscriberManager:
    def __init__(self) -> None:
        self._topic_subscribers: DefaultDict[str, List[Subscriber]] = defaultdict(list)

    def subscribe(self, topic: str, subscriber: Subscriber) -> None:
        if not callable(subscriber):
            raise TypeError("Subscriber must be callable.")
        self._topic_subscribers[topic].append(subscriber)

    def get_subscribers(self, topic: str) -> List[Subscriber]:
        return list(self._topic_subscribers.get(topic, []))

    def subscriber_count(self, topic: str) -> int:
        return len(self._topic_subscribers.get(topic, []))
