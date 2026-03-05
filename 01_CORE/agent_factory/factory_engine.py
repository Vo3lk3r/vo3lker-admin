from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent_factory.agent_generator import generate_from_template

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = ROOT / "01_CORE" / "agent_factory" / "templates"
LOG_FILE = ROOT / "01_CORE" / "agent_factory" / "logs" / "agent_factory.log"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_log(event: str, payload: dict[str, Any]) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def list_templates() -> list[str]:
    if not TEMPLATES_DIR.exists():
        return []
    return sorted([p.name for p in TEMPLATES_DIR.glob("*.json") if p.is_file()])


def generate_agent(template_name: str) -> dict[str, Any]:
    result = generate_from_template(template_name=template_name)
    _append_log("factory_generate_agent", {"template": template_name, "ok": result.get("ok", False), "agent_id": result.get("agent_id", "")})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Agent Factory Engine")
    parser.add_argument("--list", action="store_true", help="List available templates")
    parser.add_argument("--generate", default="", help="Generate agent from template name")
    args = parser.parse_args()

    if args.list:
        payload = {"templates": list_templates()}
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 0

    if args.generate:
        payload = generate_agent(args.generate)
        print(json.dumps(payload, ensure_ascii=True, indent=2))
        return 0 if payload.get("ok", False) else 1

    print(json.dumps({"ok": False, "error": "use --list or --generate <template.json>"}, ensure_ascii=True, indent=2))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
