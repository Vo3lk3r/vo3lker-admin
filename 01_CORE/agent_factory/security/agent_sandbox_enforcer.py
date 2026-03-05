from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
POLICY_FILE = ROOT / "01_CORE" / "agent_factory" / "security" / "agent_sandbox_policy.json"
SANDBOX_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "agent_sandbox.log"

try:
    from guardian.guardian_engine import audit_log, record_violation, validate_path  # type: ignore
    GUARDIAN_AVAILABLE = True
except Exception:
    core_dir = ROOT / "01_CORE"
    if str(core_dir) not in sys.path:
        sys.path.insert(0, str(core_dir))
    try:
        from guardian.guardian_engine import audit_log, record_violation, validate_path  # type: ignore
        GUARDIAN_AVAILABLE = True
    except Exception:  # pragma: no cover
        GUARDIAN_AVAILABLE = False

        def record_violation(_event: dict[str, Any]) -> None:
            return None

        def audit_log(_event: dict[str, Any]) -> None:
            return None

        def validate_path(_path: str) -> dict[str, Any]:
            return {"allowed": True, "reason": "guardian_unavailable"}


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _append_log(event: str, payload: dict[str, Any]) -> None:
    SANDBOX_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with SANDBOX_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _contains_traversal(path_value: str) -> bool:
    return any(part == ".." for part in Path(path_value).parts)


def _load_policy() -> dict[str, Any]:
    default = {"default_allow_write": ["04_OUTPUT\\agents"], "agents": {}}
    data = _read_json(POLICY_FILE, default)
    if not isinstance(data, dict):
        return default
    if not isinstance(data.get("default_allow_write"), list):
        data["default_allow_write"] = default["default_allow_write"]
    if not isinstance(data.get("agents"), dict):
        data["agents"] = {}
    return data


def _normalize_root(path_value: str) -> Path | None:
    candidate = Path(path_value)
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    resolved = candidate.resolve(strict=False)
    if not _within(resolved, ROOT.resolve(strict=False)):
        return None
    return resolved


def allowed_paths_for(agent_id: str) -> list[str]:
    policy = _load_policy()
    agents = policy.get("agents", {})
    defaults = policy.get("default_allow_write", [])
    selected = defaults
    if isinstance(agents, dict):
        cfg = agents.get(str(agent_id), {})
        if isinstance(cfg, dict) and isinstance(cfg.get("allow_write"), list) and cfg.get("allow_write"):
            selected = cfg["allow_write"]

    roots: list[str] = []
    for root in selected:
        root_str = str(root).strip()
        if not root_str:
            continue
        normalized = _normalize_root(root_str)
        if normalized is not None:
            roots.append(str(normalized))

    _append_log("allowed_paths_resolved", {"agent_id": agent_id, "roots": roots})
    return roots


def _block(agent_id: str, target_path: str, reason: str) -> dict[str, Any]:
    payload = {"agent_id": agent_id, "target_path": target_path, "decision": "block", "reason": reason}
    _append_log("write_blocked", payload)
    record_violation(
        {
            "source": "agent_sandbox",
            "decision": "block",
            "reason": reason,
            "agent_id": agent_id,
            "path": target_path,
        }
    )
    return {"allowed": False, "reason": reason, "agent_id": agent_id, "target_path": target_path}


def validate_write_path(agent_id: str, target_path: str) -> dict[str, Any]:
    path_str = str(target_path).strip()
    if not path_str:
        return _block(agent_id, target_path, "empty_target_path")
    if _contains_traversal(path_str):
        return _block(agent_id, target_path, "path_traversal_blocked")

    raw_target = Path(path_str)
    if not raw_target.is_absolute():
        raw_target = ROOT / raw_target
    resolved_target = raw_target.resolve(strict=False)
    resolved_root = ROOT.resolve(strict=False)

    if not _within(resolved_target, resolved_root):
        return _block(agent_id, target_path, "outside_sandbox_root")

    roots = [Path(p).resolve(strict=False) for p in allowed_paths_for(agent_id)]
    if not roots:
        return _block(agent_id, target_path, "no_allowed_write_roots")

    if not any(_within(resolved_target, root) for root in roots):
        return _block(agent_id, target_path, "write_root_not_allowed")

    guard_result = validate_path(str(resolved_target))
    if not guard_result.get("allowed", False):
        return _block(agent_id, target_path, str(guard_result.get("reason", "guardian_path_blocked")))

    payload = {
        "agent_id": agent_id,
        "target_path": target_path,
        "resolved_path": str(resolved_target),
        "decision": "allow",
    }
    _append_log("write_allowed", payload)
    audit_log({"source": "agent_sandbox", "decision": "allow", "agent_id": agent_id, "path": str(resolved_target)})
    return {"allowed": True, "reason": "write_allowed", "resolved_path": str(resolved_target), "agent_id": agent_id}


def safe_write(agent_id: str, target_path: str, bytes_or_text: bytes | str) -> dict[str, Any]:
    check = validate_write_path(agent_id, target_path)
    if not check.get("allowed", False):
        return {"ok": False, "error": check.get("reason", "write_blocked"), **check}

    resolved_path = Path(str(check["resolved_path"]))
    resolved_path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(bytes_or_text, bytes):
        resolved_path.write_bytes(bytes_or_text)
        size = len(bytes_or_text)
    else:
        text = str(bytes_or_text)
        resolved_path.write_text(text, encoding="utf-8")
        size = len(text.encode("utf-8"))

    payload = {"agent_id": agent_id, "path": str(resolved_path), "bytes": size}
    _append_log("write_committed", payload)
    audit_log({"source": "agent_sandbox", "decision": "allow", "event": "write_committed", "agent_id": agent_id, "path": str(resolved_path)})
    return {"ok": True, "agent_id": agent_id, "path": str(resolved_path), "bytes": size}


def write_text(agent_id: str, rel_path: str, text: str) -> dict[str, Any]:
    rel = Path(str(rel_path).strip())
    if rel.is_absolute():
        return {"ok": False, "error": "write_text_requires_relative_path", "agent_id": agent_id}
    if _contains_traversal(str(rel)):
        return {"ok": False, "error": "path_traversal_blocked", "agent_id": agent_id}

    roots = allowed_paths_for(agent_id)
    if not roots:
        return {"ok": False, "error": "no_allowed_write_roots", "agent_id": agent_id}

    target = Path(roots[0]) / rel
    return safe_write(agent_id, str(target), text)

