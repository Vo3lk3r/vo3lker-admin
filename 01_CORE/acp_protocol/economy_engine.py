from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any
from uuid import uuid4


def _utc_now_iso() -> str:
  return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class Wallet:
  agent_id: str
  balance: int = 0
  lifetime_earned: int = 0
  lifetime_spent: int = 0
  updated_at: str = field(default_factory=_utc_now_iso)


@dataclass(slots=True)
class LedgerEntry:
  entry_id: str
  entry_type: str
  amount: int
  actor_id: str
  counterparty_id: str | None = None
  reference: str | None = None
  metadata: dict[str, Any] = field(default_factory=dict)
  created_at: str = field(default_factory=_utc_now_iso)


class EconomyEngine:
  def __init__(self) -> None:
    self._lock = RLock()
    self._wallets: dict[str, Wallet] = {}
    self._ledger: list[LedgerEntry] = []

  def get_wallet(self, agent_id: str) -> Wallet:
    with self._lock:
      wallet = self._wallets.get(agent_id)
      if wallet is None:
        wallet = Wallet(agent_id=agent_id)
        self._wallets[agent_id] = wallet
      return wallet

  def reward_work(self, agent_id: str, amount: int, reason: str, reference: str | None = None) -> LedgerEntry:
    if amount <= 0:
      raise ValueError("Reward amount must be greater than zero.")
    with self._lock:
      wallet = self.get_wallet(agent_id)
      wallet.balance += amount
      wallet.lifetime_earned += amount
      wallet.updated_at = _utc_now_iso()
      entry = self._add_entry(
        entry_type="reward",
        amount=amount,
        actor_id=agent_id,
        reference=reference,
        metadata={"reason": reason},
      )
      return entry

  def charge_usage(self, agent_id: str, amount: int, reason: str, reference: str | None = None) -> LedgerEntry:
    if amount <= 0:
      raise ValueError("Charge amount must be greater than zero.")
    with self._lock:
      wallet = self.get_wallet(agent_id)
      if wallet.balance < amount:
        raise RuntimeError(f"Insufficient balance for {agent_id}.")
      wallet.balance -= amount
      wallet.lifetime_spent += amount
      wallet.updated_at = _utc_now_iso()
      entry = self._add_entry(
        entry_type="charge",
        amount=amount,
        actor_id=agent_id,
        reference=reference,
        metadata={"reason": reason},
      )
      return entry

  def transfer(self, from_agent: str, to_agent: str, amount: int, reason: str) -> tuple[LedgerEntry, LedgerEntry]:
    if amount <= 0:
      raise ValueError("Transfer amount must be greater than zero.")
    with self._lock:
      from_wallet = self.get_wallet(from_agent)
      to_wallet = self.get_wallet(to_agent)
      if from_wallet.balance < amount:
        raise RuntimeError(f"Insufficient balance for {from_agent}.")

      from_wallet.balance -= amount
      from_wallet.lifetime_spent += amount
      from_wallet.updated_at = _utc_now_iso()

      to_wallet.balance += amount
      to_wallet.lifetime_earned += amount
      to_wallet.updated_at = _utc_now_iso()

      debit = self._add_entry(
        entry_type="transfer_debit",
        amount=amount,
        actor_id=from_agent,
        counterparty_id=to_agent,
        metadata={"reason": reason},
      )
      credit = self._add_entry(
        entry_type="transfer_credit",
        amount=amount,
        actor_id=to_agent,
        counterparty_id=from_agent,
        metadata={"reason": reason},
      )
      return debit, credit

  def get_ledger(self, limit: int = 100) -> list[LedgerEntry]:
    with self._lock:
      return self._ledger[-limit:]

  def _add_entry(
    self,
    entry_type: str,
    amount: int,
    actor_id: str,
    counterparty_id: str | None = None,
    reference: str | None = None,
    metadata: dict[str, Any] | None = None,
  ) -> LedgerEntry:
    entry = LedgerEntry(
      entry_id=f"ledger-{uuid4()}",
      entry_type=entry_type,
      amount=amount,
      actor_id=actor_id,
      counterparty_id=counterparty_id,
      reference=reference,
      metadata=dict(metadata or {}),
    )
    self._ledger.append(entry)
    return entry
