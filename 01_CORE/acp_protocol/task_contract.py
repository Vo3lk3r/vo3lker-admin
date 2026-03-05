from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


VALID_TRANSITIONS: dict[str, set[str]] = {
  "draft": {"active", "cancelled"},
  "active": {"completed", "breached", "cancelled"},
  "completed": set(),
  "breached": set(),
  "cancelled": set(),
}


@dataclass(slots=True)
class TaskContract:
  contract_id: str
  assigner_id: str
  assignee_id: str
  title: str
  objectives: list[str]
  reward_units: int
  deadline: str | None = None
  status: str = "draft"
  terms: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)
  updated_at: str = field(default_factory=_utc_now_iso)


class TaskContractManager:
  def __init__(self) -> None:
    self._lock = RLock()
    self._contracts: dict[str, TaskContract] = {}

  def create_contract(
    self,
    assigner_id: str,
    assignee_id: str,
    title: str,
    objectives: list[str],
    reward_units: int,
    deadline: str | None = None,
    terms: dict[str, Any] | None = None,
  ) -> TaskContract:
    if not assigner_id.strip() or not assignee_id.strip():
      raise ValueError("Assigner and assignee ids are required.")
    if not title.strip():
      raise ValueError("Title is required.")
    if not objectives:
      raise ValueError("At least one objective is required.")
    if reward_units < 0:
      raise ValueError("Reward units must be non-negative.")

    contract = TaskContract(
      contract_id=f"contract-{uuid4()}",
      assigner_id=assigner_id.strip(),
      assignee_id=assignee_id.strip(),
      title=title.strip(),
      objectives=[x.strip() for x in objectives if x.strip()],
      reward_units=reward_units,
      deadline=deadline,
      terms=dict(terms or {}),
    )
    if not contract.objectives:
      raise ValueError("Objectives must contain non-empty entries.")

    with self._lock:
      self._contracts[contract.contract_id] = contract
    return contract

  def get_contract(self, contract_id: str) -> TaskContract:
    with self._lock:
      contract = self._contracts.get(contract_id)
      if contract is None:
        raise KeyError(f"Unknown contract id: {contract_id}")
      return contract

  def transition_status(self, contract_id: str, to_status: str) -> TaskContract:
    with self._lock:
      contract = self.get_contract(contract_id)
      allowed = VALID_TRANSITIONS.get(contract.status, set())
      if to_status not in allowed:
        raise ValueError(f"Invalid transition from {contract.status} to {to_status}")
      contract.status = to_status
      contract.updated_at = _utc_now_iso()
      return contract

  def list_contracts_for_agent(self, agent_id: str) -> list[TaskContract]:
    with self._lock:
      return [
        x
        for x in self._contracts.values()
        if x.assigner_id == agent_id or x.assignee_id == agent_id
      ]
