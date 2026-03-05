from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional


@dataclass(slots=True)
class CommandRequest:
    name: str
    payload: Dict[str, Any] = field(default_factory=dict)
    priority: int = 100
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(slots=True)
class CommandResult:
    success: bool
    command: str
    result: Any = None
    error: Optional[str] = None
    correlation_id: Optional[str] = None
    processed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "command": self.command,
            "result": self.result,
            "error": self.error,
            "correlation_id": self.correlation_id,
            "processed_at": self.processed_at.isoformat(),
        }


CommandHandler = Callable[[CommandRequest], Any]
