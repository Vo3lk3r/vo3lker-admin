from __future__ import annotations

from typing import Any, Dict

from state_store import StateStore


class StateQueryInterface:
    def __init__(self, store: StateStore) -> None:
        self._store = store

    def get_system_status(self) -> Dict[str, Any]:
        return self._store.get_system_state()

    def get_agent_status(self, agent_id: str) -> Dict[str, Any]:
        return self._store.get_agent_state(agent_id)

    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        return self._store.get_workflow_state(workflow_id)

    def get_full_status(self) -> Dict[str, Any]:
        return self._store.get_full_state()
