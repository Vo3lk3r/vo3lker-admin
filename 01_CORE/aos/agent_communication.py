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
class AgentMessage:
  message_id: str
  sender_id: str
  recipient_id: str
  topic: str
  payload: dict[str, Any]
  status: str = "queued"
  created_at: str = field(default_factory=_utc_now_iso)
  delivered_at: str | None = None


class AgentCommunicationBus:
  def __init__(self) -> None:
    self._lock = RLock()
    self._inbox: dict[str, deque[AgentMessage]] = defaultdict(deque)
    self._messages: dict[str, AgentMessage] = {}

  def send(self, sender_id: str, recipient_id: str, topic: str, payload: dict[str, Any]) -> AgentMessage:
    if not sender_id.strip() or not recipient_id.strip() or not topic.strip():
      raise ValueError("sender_id, recipient_id and topic are required.")
    msg = AgentMessage(
      message_id=f"msg-{uuid4()}",
      sender_id=sender_id.strip(),
      recipient_id=recipient_id.strip(),
      topic=topic.strip(),
      payload=dict(payload),
    )
    with self._lock:
      self._inbox[msg.recipient_id].append(msg)
      self._messages[msg.message_id] = msg
      return msg

  def receive(self, recipient_id: str, max_items: int = 50) -> list[AgentMessage]:
    if max_items <= 0:
      raise ValueError("max_items must be greater than zero.")
    with self._lock:
      queue = self._inbox[recipient_id]
      result: list[AgentMessage] = []
      while queue and len(result) < max_items:
        msg = queue.popleft()
        msg.status = "delivered"
        msg.delivered_at = _utc_now_iso()
        result.append(msg)
      return result

  def get(self, message_id: str) -> AgentMessage:
    with self._lock:
      msg = self._messages.get(message_id)
      if msg is None:
        raise KeyError(f"Unknown message id: {message_id}")
      return msg
