from __future__ import annotations

from typing import Any

from civilization.civ_common import ROOT, append_text_log, audit_event, now_iso, read_json, write_json
from civilization.tickets.ticket_engine import create_ticket

AGENT_FACTORY_REQUESTS = ROOT / "01_CORE" / "agent_factory" / "agent_requests.json"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "civ_engine.log"


def request_agent(request_payload: dict[str, Any]) -> dict[str, Any]:
    row = {
        "id": f"hire_{now_iso().replace(':', '').replace('-', '')}",
        "created_at": now_iso(),
        "role_needed": str(request_payload.get("role_needed", "analysis_agent")),
        "tasks": request_payload.get("tasks", []),
        "tools_needed": request_payload.get("tools_needed", []),
        "permissions": request_payload.get("permissions", {}),
        "test_cases": request_payload.get("test_cases", []),
        "status": "queued",
    }

    if AGENT_FACTORY_REQUESTS.exists():
        rows = read_json(AGENT_FACTORY_REQUESTS, [])
        if not isinstance(rows, list):
            rows = []
        rows.append(row)
        write_json(AGENT_FACTORY_REQUESTS, rows)
        mode = "agent_factory"
    else:
        ticket = create_ticket(
            {
                "title": f"Stub hiring request for {row['role_needed']}",
                "requester_role": "cto",
                "owner_role": "coo",
                "priority": "normal",
                "risk": "medium",
                "workflow_id": "system_health",
                "status": "queued",
                "notes": [{"time": now_iso(), "note": "Agent Factory unavailable, created stub ticket."}],
            }
        )
        row["status"] = "stub_ticket"
        row["stub_ticket_id"] = ticket["id"]
        mode = "stub_ticket"

    append_text_log(LOG_FILE, f"hiring_request id={row['id']} mode={mode}")
    audit_event("hiring_request", {"request": row, "mode": mode})
    return {"mode": mode, "request": row}
