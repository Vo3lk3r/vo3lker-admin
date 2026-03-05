from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Dict


class StateTransition:
    @staticmethod
    def build_entry(domain: str, target_id: str, before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "domain": domain,
            "target_id": target_id,
            "before": deepcopy(before),
            "after": deepcopy(after),
            "changed_at": datetime.now(timezone.utc).isoformat(),
        }
