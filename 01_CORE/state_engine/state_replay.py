from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, Iterable, List, Optional


class StateReplay:
    @staticmethod
    def replay(history_entries: Iterable[Dict[str, Any]], domain: Optional[str] = None) -> List[Dict[str, Any]]:
        output: List[Dict[str, Any]] = []
        for entry in history_entries:
            if domain is not None and entry.get("domain") != domain:
                continue
            output.append(deepcopy(entry))
        return output

    @staticmethod
    def restore_from_snapshot(snapshot: Dict[str, Any]) -> Dict[str, Any]:
        return deepcopy(snapshot.get("state", {}))
