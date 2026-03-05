from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List

from event_registry import Event


class EventPersistence:
    def __init__(self, history_file: Path) -> None:
        self._history_file = history_file
        self._history_file.parent.mkdir(parents=True, exist_ok=True)
        if not self._history_file.exists():
            self._history_file.write_text("", encoding="utf-8")

    def append(self, event: Event) -> None:
        with self._history_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event.to_dict(), ensure_ascii=True) + "\n")

    def load_all(self) -> List[Event]:
        events: List[Event] = []
        for item in self._iter_json_lines():
            events.append(
                Event(
                    name=item.get("name", ""),
                    payload=item.get("payload", {}),
                    source=item.get("source", "system"),
                    correlation_id=item.get("correlation_id"),
                    metadata=item.get("metadata", {}),
                )
            )
        return events

    def _iter_json_lines(self) -> Iterable[dict]:
        text = self._history_file.read_text(encoding="utf-8")
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue
