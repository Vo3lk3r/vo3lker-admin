from __future__ import annotations

from collections import deque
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
  subject: str
  payload: dict[str, Any]
  priority: int = 5
  status: str = "queued"
  created_at: str = field(default_factory=_utc_now_iso)
  delivered_at: str | None = None
  acknowledged_at: str | None = None


class CommunicationBus:
  def __init__(self) -> None:
    self._lock = RLock()
    self._inboxes: dict[str, deque[Message]] = {}
    self._messages: dict[str, Message] = {}

  def send_message(
    self,
    sender_id: str,
    recipient_id: str,
    subject: str,
    payload: dict[str, Any],
    priority: int = 5,
  ) -> Message:
    if not sender_id.strip() or not recipient_id.strip():
      raise ValueError("Sender and recipient ids are required.")
    if not subject.strip():
      raise ValueError("Message subject is required.")
    if priority < 1 or priority > 10:
      raise ValueError("Priority must be between 1 and 10.")

    msg = Message(
      message_id=f"msg-{uuid4()}",
      sender_id=sender_id.strip(),
      recipient_id=recipient_id.strip(),
      subject=subject.strip(),
      payload=dict(payload),
      priority=priority,
    )

    with self._lock:
      inbox = self._inboxes.setdefault(msg.recipient_id, deque())
      inbox.append(msg)
      self._messages[msg.message_id] = msg
    return msg

  def fetch_messages(
    self,
    recipient_id: str,
    limit: int = 50,
    mark_delivered: bool = True,
  ) -> list[Message]:
    if limit <= 0:
      raise ValueError("Limit must be greater than 0.")

    with self._lock:
      inbox = self._inboxes.get(recipient_id, deque())
      result = list(inbox)[:limit]
      if mark_delivered:
        now = _utc_now_iso()
        for msg in result:
          msg.status = "delivered"
          msg.delivered_at = msg.delivered_at or now
      return result

  def acknowledge_message(self, message_id: str) -> Message:
    with self._lock:
      message = self._messages.get(message_id)
      if message is None:
        raise KeyError(f"Unknown message id: {message_id}")
      message.status = "acknowledged"
      message.acknowledged_at = _utc_now_iso()
      return message

  def get_message(self, message_id: str) -> Message:
    with self._lock:
      message = self._messages.get(message_id)
      if message is None:
        raise KeyError(f"Unknown message id: {message_id}")
      return message
