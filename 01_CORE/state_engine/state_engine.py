from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Union
from uuid import uuid4

from state_history import StateHistory
from state_persistence import StatePersistence
from state_query_interface import StateQueryInterface
from state_replay import StateReplay
from state_snapshot import StateSnapshot
from state_store import StateStore
from state_sync import StateSync
from state_transition import StateTransition
from state_validator import StateValidator


class StateEngine:
    def __init__(self, log_file: Optional[Union[str, Path]] = None) -> None:
        self.store = StateStore()
        self.validator = StateValidator()
        self.history = StateHistory(max_items=2000)
        self.query = StateQueryInterface(self.store)
        self.replay = StateReplay()
        self.sync = StateSync()
        self.logger = self._build_logger(log_file)
        base = Path(__file__).parent
        self.persistence = StatePersistence(
            snapshot_file=base / "state_snapshots.jsonl",
            history_file=base / "state_history.jsonl",
        )
        self.metrics = {
            "transitions": 0,
            "validation_failures": 0,
            "snapshots": 0,
            "restores": 0,
            "sync_operations": 0,
        }

    def register_transition_rule(self, domain: str, rule) -> None:
        self.validator.register_transition_rule(domain, rule)

    def update_system_state(self, patch: Dict[str, Any], target_id: str = "system") -> Dict[str, Any]:
        before = self.store.get_system_state()
        after = {**before, **patch}
        ok, err = self.validator.validate_transition("system", before, after)
        if not ok:
            self.metrics["validation_failures"] += 1
            self.logger.warning("System transition rejected: %s", err)
            return {"success": False, "error": err}

        self.store.set_system_state(patch)
        entry = StateTransition.build_entry("system", target_id, before, self.store.get_system_state())
        self._record_transition(entry)
        return {"success": True, "state": self.store.get_system_state()}

    def update_agent_state(self, agent_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
        before = self.store.get_agent_state(agent_id)
        after = {**before, **patch}
        ok, err = self.validator.validate_transition("agent", before, after)
        if not ok:
            self.metrics["validation_failures"] += 1
            self.logger.warning("Agent transition rejected for '%s': %s", agent_id, err)
            return {"success": False, "error": err}

        self.store.set_agent_state(agent_id, patch)
        entry = StateTransition.build_entry("agent", agent_id, before, self.store.get_agent_state(agent_id))
        self._record_transition(entry)
        return {"success": True, "state": self.store.get_agent_state(agent_id)}

    def update_workflow_state(self, workflow_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
        before = self.store.get_workflow_state(workflow_id)
        after = {**before, **patch}
        ok, err = self.validator.validate_transition("workflow", before, after)
        if not ok:
            self.metrics["validation_failures"] += 1
            self.logger.warning("Workflow transition rejected for '%s': %s", workflow_id, err)
            return {"success": False, "error": err}

        self.store.set_workflow_state(workflow_id, patch)
        entry = StateTransition.build_entry("workflow", workflow_id, before, self.store.get_workflow_state(workflow_id))
        self._record_transition(entry)
        return {"success": True, "state": self.store.get_workflow_state(workflow_id)}

    def save_snapshot(self, label: str = "snapshot", metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        snapshot = StateSnapshot(
            snapshot_id=str(uuid4()),
            label=label,
            metadata=metadata or {},
            state=self.store.get_full_state(),
        )
        self.persistence.save_snapshot(snapshot)
        self.metrics["snapshots"] += 1
        self.logger.info("Saved snapshot '%s' (%s).", snapshot.label, snapshot.snapshot_id)
        return snapshot.to_dict()

    def query_system_status(self) -> Dict[str, Any]:
        return self.query.get_full_status()

    def restore_system_state(self, snapshot_id: Optional[str] = None) -> Dict[str, Any]:
        snapshots = self.persistence.load_snapshots()
        if not snapshots:
            return {"success": False, "error": "No snapshots available."}

        selected = None
        if snapshot_id is None:
            selected = snapshots[-1]
        else:
            for item in snapshots:
                if item.get("snapshot_id") == snapshot_id:
                    selected = item
                    break

        if selected is None:
            return {"success": False, "error": f"Snapshot '{snapshot_id}' not found."}

        restored_state = self.replay.restore_from_snapshot(selected)
        self.store.replace_full_state(restored_state)
        self.metrics["restores"] += 1
        self.logger.info("Restored snapshot '%s'.", selected.get("snapshot_id"))
        return {"success": True, "restored_snapshot": selected.get("snapshot_id"), "state": self.store.get_full_state()}

    def replay_state_transitions(self, domain: Optional[str] = None):
        history = self.persistence.load_history()
        return self.replay.replay(history, domain=domain)

    def sync_remote_state(self, remote_state: Dict[str, Any]) -> Dict[str, Any]:
        local = self.store.get_full_state()
        merged = self.sync.merge_remote(local, remote_state)
        self.store.replace_full_state(merged)
        self.metrics["sync_operations"] += 1
        self.logger.info("Synchronized state from remote source.")
        return {"success": True, "state": self.store.get_full_state()}

    def monitor(self) -> Dict[str, Any]:
        return {
            "metrics": dict(self.metrics),
            "history_entries": len(self.history.list_entries()),
        }

    def _record_transition(self, entry: Dict[str, Any]) -> None:
        self.history.append(entry)
        self.persistence.save_history_entry(entry)
        self.metrics["transitions"] += 1
        self.logger.info("Recorded transition domain=%s target=%s", entry.get("domain"), entry.get("target_id"))

    @staticmethod
    def _build_logger(log_file: Optional[Union[str, Path]]) -> logging.Logger:
        target = Path(log_file) if log_file else Path(__file__).with_name("state_engine.log")
        target.parent.mkdir(parents=True, exist_ok=True)
        logger = logging.getLogger("vo3lkr.state_engine")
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
