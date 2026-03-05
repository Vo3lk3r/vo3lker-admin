from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
AUDIT_LOG_FILE = ROOT / "01_CORE" / "civilization" / "audits" / "audit_log.jsonl"
VIOLATIONS_FILE = ROOT / "01_CORE" / "civilization" / "governance" / "violations.jsonl"
TICKETS_FILE = ROOT / "01_CORE" / "civilization" / "tickets" / "tickets.json"
OUTPUT_ROOT = ROOT / "04_OUTPUT" / "evidence_packs"
ACTION_LOG = ROOT / "01_CORE" / "civilization" / "scripts" / "civilization_actions.log.jsonl"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                rows.append(item)
        except json.JSONDecodeError:
            continue
    return rows


def _log_action(event: str, payload: dict[str, Any]) -> None:
    _append_jsonl(
        ACTION_LOG,
        {"ts": _now_iso8601(), "component": "audits", "event": event, "payload": payload},
    )


def build_evidence_pack(ticket_id: str, workflow_id: str) -> dict[str, Any]:
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    pack_id = f"{ticket_id}_{workflow_id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
    pack_dir = OUTPUT_ROOT / pack_id
    pack_dir.mkdir(parents=True, exist_ok=True)

    tickets = _read_json(TICKETS_FILE, [])
    ticket = next((t for t in tickets if isinstance(t, dict) and t.get("id") == ticket_id), None)

    audit_entries = [
        row
        for row in _read_jsonl(AUDIT_LOG_FILE)
        if row.get("ticket_id") == ticket_id and row.get("workflow_id") == workflow_id
    ]
    violation_entries = [
        row for row in _read_jsonl(VIOLATIONS_FILE) if row.get("workflow_id") == workflow_id
    ]

    manifest = {
        "pack_id": pack_id,
        "generated_at": _now_iso8601(),
        "ticket_id": ticket_id,
        "workflow_id": workflow_id,
        "audit_count": len(audit_entries),
        "violation_count": len(violation_entries),
    }

    (pack_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )
    (pack_dir / "ticket.json").write_text(
        json.dumps(ticket if ticket else {}, ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )
    (pack_dir / "audit_entries.json").write_text(
        json.dumps(audit_entries, ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )
    (pack_dir / "violations.json").write_text(
        json.dumps(violation_entries, ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )

    result = {
        "pack_id": pack_id,
        "path": str(pack_dir),
        "files": ["manifest.json", "ticket.json", "audit_entries.json", "violations.json"],
    }
    _log_action("build_evidence_pack", result)
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build evidence pack for a workflow run")
    parser.add_argument("--ticket-id", required=True)
    parser.add_argument("--workflow-id", required=True)
    args = parser.parse_args()

    print(json.dumps(build_evidence_pack(args.ticket_id, args.workflow_id), ensure_ascii=True, indent=2))
