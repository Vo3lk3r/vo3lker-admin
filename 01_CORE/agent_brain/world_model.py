from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()


class WorldModel:
    def __init__(self, root: Path = ROOT) -> None:
        self.root = root.resolve()
        self.base = self.root / "01_CORE" / "agent_brain" / "world_model"
        self.file = self.base / "world_model.json"
        self.log_file = self.root / "01_CORE" / "agent_brain" / "brain_logs" / "agent_brain.log"
        self.base.mkdir(parents=True, exist_ok=True)
        if not self.file.exists():
            self.file.write_text(
                json.dumps({"entities": [], "relations": [], "system_state": {}, "updated_at": ""}, ensure_ascii=True, indent=2) + "\n",
                encoding="utf-8",
            )

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _read(self) -> dict[str, Any]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {"entities": [], "relations": [], "system_state": {}, "updated_at": ""}
        except Exception:
            return {"entities": [], "relations": [], "system_state": {}, "updated_at": ""}

    def _write(self, data: dict[str, Any]) -> None:
        data["updated_at"] = self._now()
        self.file.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    def _log(self, action: str, payload: dict[str, Any]) -> None:
        row = {"timestamp": self._now(), "engine": "world_model", "action": action, **payload}
        with self.log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=True) + "\n")

    def upsert_entity(self, entity_id: str, entity_type: str, attributes: dict[str, Any]) -> dict[str, Any]:
        data = self._read()
        entities = [x for x in data.get("entities", []) if isinstance(x, dict)]
        entities = [x for x in entities if x.get("entity_id") != entity_id]
        entity = {"entity_id": entity_id, "entity_type": entity_type, "attributes": attributes, "updated_at": self._now()}
        entities.append(entity)
        data["entities"] = entities
        self._write(data)
        self._log("upsert_entity", {"entity_id": entity_id, "entity_type": entity_type})
        return entity

    def add_relation(self, source: str, relation: str, target: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        data = self._read()
        relations = data.get("relations", [])
        if not isinstance(relations, list):
            relations = []
        row = {"source": source, "relation": relation, "target": target, "metadata": metadata or {}, "timestamp": self._now()}
        relations.append(row)
        data["relations"] = relations
        self._write(data)
        self._log("add_relation", {"source": source, "relation": relation, "target": target})
        return row

    def set_system_state(self, state: dict[str, Any]) -> None:
        data = self._read()
        data["system_state"] = state
        self._write(data)
        self._log("set_system_state", {"keys": list(state.keys())})

    def snapshot(self) -> dict[str, Any]:
        return self._read()
