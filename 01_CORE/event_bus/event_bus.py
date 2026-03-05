from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from event_dispatcher import EventDispatcher
from event_persistence import EventPersistence
from event_publisher import EventPublisher
from event_queue import EventQueue
from event_registry import Event, EventRegistry
from event_replay import EventReplay
from event_router import EventRouter
from event_validator import EventRule, EventValidator
from subscriber_manager import SubscriberManager


class EventBus:
    def __init__(self, log_file: Optional[Union[str, Path]] = None) -> None:
        self.registry = EventRegistry()
        self.router = EventRouter(self.registry)
        self.subscribers = SubscriberManager()
        self.dispatcher = EventDispatcher(self.subscribers)
        self.queue = EventQueue()
        self.publisher = EventPublisher(self.queue)
        self.validator = EventValidator()
        self.logger = self._build_logger(log_file)
        self.persistence = EventPersistence(Path(__file__).with_name("event_history.jsonl"))
        self.replay = EventReplay()
        self.metrics = {
            "published": 0,
            "processed": 0,
            "delivered": 0,
            "failed_deliveries": 0,
            "validation_failures": 0,
            "queue_depth": 0,
        }

    def register_route(self, event_name: str, topic: str) -> None:
        self.registry.register_route(event_name, topic)
        self.logger.info("Route registered: %s -> %s", event_name, topic)

    def register_validator(self, event_name: str, rule: EventRule) -> None:
        self.validator.register_rule(event_name, rule)

    def subscribe(self, topic: str, subscriber) -> None:
        self.subscribers.subscribe(topic, subscriber)
        self.logger.info("Subscriber added for topic '%s'.", topic)

    def publish(self, event: Union[Event, Dict[str, Any]]) -> Dict[str, Any]:
        event_obj = self._coerce_event(event)
        ok, err = self.validator.validate(event_obj)
        if not ok:
            self.metrics["validation_failures"] += 1
            self.logger.warning("Validation failed for event '%s': %s", event_obj.name, err)
            return {"success": False, "error": err}

        self.publisher.publish(event_obj)
        self.persistence.append(event_obj)
        self.metrics["published"] += 1
        self.metrics["queue_depth"] = self.queue.size()
        self.logger.info("Published event '%s' from '%s'.", event_obj.name, event_obj.source)
        return {"success": True, "queued": True, "event": event_obj.to_dict()}

    def process_next(self) -> Optional[Dict[str, Any]]:
        event = self.queue.pop()
        if event is None:
            self.metrics["queue_depth"] = 0
            return None

        topic = self.router.route(event)
        dispatch_stats = self.dispatcher.dispatch(topic, event)
        self.metrics["processed"] += 1
        self.metrics["delivered"] += dispatch_stats["delivered"]
        self.metrics["failed_deliveries"] += dispatch_stats["failed"]
        self.metrics["queue_depth"] = self.queue.size()
        self.logger.info(
            "Processed event '%s' on topic '%s' delivered=%s failed=%s",
            event.name,
            topic,
            dispatch_stats["delivered"],
            dispatch_stats["failed"],
        )
        return {
            "success": True,
            "event": event.to_dict(),
            "topic": topic,
            "dispatch": dispatch_stats,
        }

    def process_all(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        while not self.queue.is_empty():
            if limit is not None and len(results) >= limit:
                break
            processed = self.process_next()
            if processed is None:
                break
            results.append(processed)
        return results

    def replay_events(self, name: str | None = None, source: str | None = None, publish_back: bool = False) -> List[Dict[str, Any]]:
        history = self.persistence.load_all()
        selected = list(self.replay.filter_events(history, name=name, source=source))
        if publish_back:
            for event in selected:
                self.publisher.publish(event)
            self.metrics["queue_depth"] = self.queue.size()
        return [event.to_dict() for event in selected]

    def monitor_event_flow(self) -> Dict[str, int]:
        self.metrics["queue_depth"] = self.queue.size()
        return dict(self.metrics)

    @staticmethod
    def _coerce_event(event: Union[Event, Dict[str, Any]]) -> Event:
        if isinstance(event, Event):
            return event
        if not isinstance(event, dict):
            raise TypeError("Event must be an Event object or dictionary.")
        return Event(
            name=event.get("name", ""),
            payload=event.get("payload", {}),
            source=event.get("source", "system"),
            correlation_id=event.get("correlation_id"),
            metadata=event.get("metadata", {}),
        )

    @staticmethod
    def _build_logger(log_file: Optional[Union[str, Path]]) -> logging.Logger:
        target = Path(log_file) if log_file else Path(__file__).with_name("event_bus.log")
        target.parent.mkdir(parents=True, exist_ok=True)
        logger = logging.getLogger("vo3lkr.event_bus")
        logger.setLevel(logging.INFO)
        if not any(
            isinstance(handler, logging.FileHandler) and Path(handler.baseFilename) == target
            for handler in logger.handlers
        ):
            handler = logging.FileHandler(target, encoding="utf-8")
            formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        logger.propagate = False
        return logger
