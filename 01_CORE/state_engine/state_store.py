from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict


class StateStore:
    def __init__(self) -> None:
        self._system_state: Dict[str, Any] = {}
        self._agent_state: Dict[str, Dict[str, Any]] = {}
        self._workflow_state: Dict[str, Dict[str, Any]] = {}

    def set_system_state(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        self._system_state.update(patch)
        return self.get_system_state()

    def set_agent_state(self, agent_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
        existing = self._agent_state.get(agent_id, {})
        existing.update(patch)
        self._agent_state[agent_id] = existing
        return deepcopy(existing)

    def set_workflow_state(self, workflow_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
        existing = self._workflow_state.get(workflow_id, {})
        existing.update(patch)
        self._workflow_state[workflow_id] = existing
        return deepcopy(existing)

    def get_system_state(self) -> Dict[str, Any]:
        return deepcopy(self._system_state)

    def get_agent_state(self, agent_id: str) -> Dict[str, Any]:
        return deepcopy(self._agent_state.get(agent_id, {}))

    def get_workflow_state(self, workflow_id: str) -> Dict[str, Any]:
        return deepcopy(self._workflow_state.get(workflow_id, {}))

    def get_full_state(self) -> Dict[str, Any]:
        return {
            "system": self.get_system_state(),
            "agents": deepcopy(self._agent_state),
            "workflows": deepcopy(self._workflow_state),
        }

    def replace_full_state(self, state: Dict[str, Any]) -> None:
        self._system_state = deepcopy(state.get("system", {}))
        self._agent_state = deepcopy(state.get("agents", {}))
        self._workflow_state = deepcopy(state.get("workflows", {}))
