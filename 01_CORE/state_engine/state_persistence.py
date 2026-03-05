from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from state_snapshot import StateSnapshot


class StatePersistence:
    def __init__(self, snapshot_file: Path, history_file: Path) -> None:
        self._snapshot_file = snapshot_file
        self._history_file = history_file
        self._snapshot_file.parent.mkdir(parents=True, exist_ok=True)
        if not self._snapshot_file.exists():
            self._snapshot_file.write_text("", encoding="utf-8")
        if not self._history_file.exists():
            self._history_file.write_text("", encoding="utf-8")

    def save_snapshot(self, snapshot: StateSnapshot) -> None:
        with self._snapshot_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(snapshot.to_dict(), ensure_ascii=True) + "\n")

    def save_history_entry(self, entry: Dict[str, Any]) -> None:
        with self._history_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=True) + "\n")

    def load_snapshots(self) -> List[Dict[str, Any]]:
        return self._load_json_lines(self._snapshot_file)

    def load_history(self) -> List[Dict[str, Any]]:
        return self._load_json_lines(self._history_file)

    @staticmethod
    def _load_json_lines(path: Path) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return items
