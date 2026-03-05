from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Message:
  message_id: str
  sender_id: str
  recipient_id: str
  topic: str
  payload: dict[str, Any]
  created_at: str = field(default_factory=_utc_now_iso)


class AgentMessaging:
  def __init__(self) -> None:
    self._lock = RLock()
    self._inboxes: dict[str, deque[Message]] = defaultdict(deque)

  def enable_agent_messaging(self, sender_id: str, recipient_id: str, topic: str, payload: dict[str, Any]) -> Message:
    msg = Message(
      message_id=f"msg-{uuid4()}",
      sender_id=sender_id,
      recipient_id=recipient_id,
      topic=topic,
      payload=dict(payload),
    )
    with self._lock:
      self._inboxes[recipient_id].append(msg)
      return msg

  def receive(self, agent_id: str, limit: int = 50) -> list[Message]:
    with self._lock:
      queue = self._inboxes[agent_id]
      out: list[Message] = []
      while queue and len(out) < limit:
        out.append(queue.popleft())
      return out
