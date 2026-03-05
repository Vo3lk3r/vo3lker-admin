from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict


class StateSync:
    @staticmethod
    def merge_remote(local_state: Dict[str, Any], remote_state: Dict[str, Any]) -> Dict[str, Any]:
        merged = deepcopy(local_state)
        for section, section_value in remote_state.items():
            if isinstance(section_value, dict) and isinstance(merged.get(section), dict):
                merged[section] = {**merged[section], **section_value}
            else:
                merged[section] = deepcopy(section_value)
        return merged
