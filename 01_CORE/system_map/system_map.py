from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\Users\volke\Vo3lk3r").resolve()
SYSTEM_MAP_DIR = ROOT / "01_CORE" / "system_map"
OUT_JSON = SYSTEM_MAP_DIR / "system_map.json"
OUT_MD = SYSTEM_MAP_DIR / "system_map.md"

MODULE_SPECS: list[dict[str, Any]] = [
    {
        "module_name": "monitoring",
        "path": "01_CORE\\monitoring",
        "key_files": [
            "README.md",
            "module_config.json",
            "app\\vo3lkr_control_center.py",
        ],
    },
    {
        "module_name": "sandbox",
        "path": "01_CORE\\sandbox",
        "key_files": [
            "README.md",
            "sandbox_policy.json",
            "sandbox_guard.ps1",
            "sandbox_exec.ps1",
        ],
    },
    {
        "module_name": "repo_guardian",
        "path": "tools\\repo_guardian",
        "key_files": [
            "repo_guardian.ps1",
            "README.md",
        ],
    },
    {
        "module_name": "scripts",
        "path": "scripts",
        "key_files": [
            "README.md",
        ],
    },
    {
        "module_name": "logs",
        "path": "logs",
        "key_files": [
            "README.md",
        ],
    },
    {
        "module_name": "data",
        "path": "data",
        "key_files": [
            "README.md",
        ],
    },
]


def _iso_from_ts(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()


def _latest_modified(path: Path) -> str | None:
    if not path.exists():
        return None

    latest_ts = path.stat().st_mtime
    if path.is_dir():
        for item in path.rglob("*"):
            try:
                mtime = item.stat().st_mtime
            except OSError:
                continue
            if mtime > latest_ts:
                latest_ts = mtime
    return _iso_from_ts(latest_ts)


def _health_hint(exists: bool, present: list[str], required_count: int) -> str:
    if not exists:
        return "missing_module"
    if required_count == 0:
        return "present"
    if len(present) == required_count:
        return "ok"
    if len(present) > 0:
        return "partial_keys"
    return "no_key_files_detected"


def build_system_map() -> dict[str, Any]:
    modules: list[dict[str, Any]] = []

    for spec in MODULE_SPECS:
        rel_path = str(spec["path"])
        module_path = ROOT / rel_path
        key_files = [str(x) for x in spec.get("key_files", [])]

        present: list[str] = []
        if module_path.exists() and module_path.is_dir():
            for rel_key in key_files:
                key_path = module_path / rel_key
                if key_path.exists() and key_path.is_file():
                    present.append(rel_key.replace("/", "\\"))

        entry = {
            "module_name": str(spec["module_name"]),
            "path": rel_path.replace("/", "\\"),
            "exists": bool(module_path.exists() and module_path.is_dir()),
            "key_files_present": present,
            "last_modified": _latest_modified(module_path),
            "health_hint": _health_hint(bool(module_path.exists() and module_path.is_dir()), present, len(key_files)),
        }
        modules.append(entry)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(ROOT),
        "modules": modules,
    }


def render_markdown(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# VO3LK3R System Map")
    lines.append("")
    lines.append(f"- Generated at: `{payload['generated_at']}`")
    lines.append(f"- Root: `{payload['root']}`")
    lines.append("")
    lines.append("| module_name | path | exists | key_files_present | last_modified | health_hint |")
    lines.append("|---|---|---|---|---|---|")

    for module in payload["modules"]:
        keys = ", ".join(module["key_files_present"]) if module["key_files_present"] else "-"
        last_modified = module["last_modified"] if module["last_modified"] else "-"
        lines.append(
            f"| {module['module_name']} | `{module['path']}` | {str(module['exists']).lower()} | `{keys}` | `{last_modified}` | {module['health_hint']} |"
        )

    lines.append("")
    return "\n".join(lines)


def write_outputs() -> int:
    SYSTEM_MAP_DIR.mkdir(parents=True, exist_ok=True)

    payload = build_system_map()
    markdown = render_markdown(payload)

    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text(markdown, encoding="utf-8")

    print(json.dumps({"ok": True, "json": str(OUT_JSON), "md": str(OUT_MD)}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(write_outputs())
