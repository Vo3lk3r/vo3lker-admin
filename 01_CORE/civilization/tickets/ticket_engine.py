from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
TICKETS_FILE = ROOT / "01_CORE" / "civilization" / "tickets" / "tickets.json"
LOG_FILE = ROOT / "01_CORE" / "civilization" / "scripts" / "civilization_actions.log.jsonl"

ALLOWED_OWNER_ROLES = {"ops", "dev", "legal", "finance"}
ALLOWED_RISK = {"low", "med", "high"}
ALLOWED_STATUSES = {"new", "queued", "running", "blocked", "done", "failed"}


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    _ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _log_action(event: str, payload: dict[str, Any]) -> None:
    _ensure_parent(LOG_FILE)
    entry = {"ts": _now_iso8601(), "component": "tickets", "event": event, "payload": payload}
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=True) + "\n")


def _next_ticket_id(tickets: list[dict[str, Any]]) -> str:
    max_id = 0
    for ticket in tickets:
        ticket_id = str(ticket.get("id", ""))
        if ticket_id.startswith("TCK-"):
            try:
                max_id = max(max_id, int(ticket_id.split("-", 1)[1]))
            except ValueError:
                continue
    return f"TCK-{max_id + 1:04d}"


def _validate_ticket_fields(ticket: dict[str, Any]) -> None:
    if ticket["owner_role"] not in ALLOWED_OWNER_ROLES:
        raise ValueError(f"Invalid owner_role: {ticket['owner_role']}")
    if ticket["risk"] not in ALLOWED_RISK:
        raise ValueError(f"Invalid risk: {ticket['risk']}")
    if ticket["status"] not in ALLOWED_STATUSES:
        raise ValueError(f"Invalid status: {ticket['status']}")
    if not isinstance(ticket["priority"], int) or ticket["priority"] < 1:
        raise ValueError("priority must be an integer >= 1")


def list_tickets() -> list[dict[str, Any]]:
    tickets = _read_json(TICKETS_FILE, [])
    if not isinstance(tickets, list):
        raise ValueError("tickets.json must contain a JSON array")
    _log_action("list_tickets", {"count": len(tickets)})
    return tickets


def create_ticket(
    title: str,
    owner_role: str,
    priority: int,
    risk: str,
    workflow_id: str,
) -> dict[str, Any]:
    tickets = _read_json(TICKETS_FILE, [])
    if not isinstance(tickets, list):
        tickets = []

    ticket = {
        "id": _next_ticket_id(tickets),
        "title": title,
        "owner_role": owner_role,
        "priority": priority,
        "risk": risk,
        "workflow_id": workflow_id,
        "status": "new",
        "created_at": _now_iso8601(),
    }
    _validate_ticket_fields(ticket)
    tickets.append(ticket)
    _write_json(TICKETS_FILE, tickets)
    _log_action("create_ticket", {"ticket_id": ticket["id"], "workflow_id": workflow_id})
    return ticket


def update_ticket_status(ticket_id: str, status: str) -> dict[str, Any]:
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"Invalid status: {status}")

    tickets = _read_json(TICKETS_FILE, [])
    if not isinstance(tickets, list):
        raise ValueError("tickets.json must contain a JSON array")

    for ticket in tickets:
        if str(ticket.get("id")) == ticket_id:
            ticket["status"] = status
            _write_json(TICKETS_FILE, tickets)
            _log_action("update_ticket_status", {"ticket_id": ticket_id, "status": status})
            return ticket

    raise ValueError(f"Ticket not found: {ticket_id}")
