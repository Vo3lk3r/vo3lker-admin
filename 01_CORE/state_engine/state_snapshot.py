from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional


@dataclass(slots=True)
class StateSnapshot:
    state: Dict[str, Any]
    label: str = "snapshot"
    metadata: Dict[str, Any] = field(default_factory=dict)
    snapshot_id: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "label": self.label,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "state": self.state,
        }
