from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


AUTO = "<auto>"


def project_root() -> Path:
    # Contract: treat repo root as parents[1]
    return Path(__file__).resolve().parents[1]


def _as_abs_path(path_str: str, *, repo_root: Path) -> Path:
    p = Path(path_str)
    return (p if p.is_absolute() else (repo_root / p)).resolve()


def _deep_merge(base: Any, override: Any) -> Any:
    # Dicts merge recursively; lists/scalars replace.
    if isinstance(base, dict) and isinstance(override, dict):
        out = dict(base)
        for k, v in override.items():
            if k in out:
                out[k] = _deep_merge(out[k], v)
            else:
                out[k] = v
        return out
    return override


def _read_json_if_exists(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Config must be a JSON object: {path}")
    return payload


def _template_path(repo_root: Path) -> Path:
    return (repo_root / "01_SYSTEM" / "base" / "CONNECTOR_CONFIG.template.json").resolve()


def default_config_path(repo_root: Path) -> Path:
    return (repo_root / "01_SYSTEM" / "base" / "CONNECTOR_CONFIG.json").resolve()


def _builtin_template_defaults() -> dict[str, Any]:
    return {
        "enabled_connectors": ["telegram", "email"],
        "paths": {
            "repo_root": AUTO,
            "ssot_root": AUTO,
            "inbox": {"telegram": "data/inbox/telegram", "email": "data/inbox/email"},
            "outbox": {"telegram": "data/outbox/telegram", "email": "data/outbox/email"},
        },
        "defaults": {"zip": True, "debug_paths": False, "limit": 0, "skip_processed": True},
    }


def resolve_ssot_root(repo_root: Path, ssot_root_value: str | None) -> Path:
    """Resolve SSOT root using existing VO3LK3R_HOME fallback logic.

    If ssot_root_value is None or "<auto>", resolve in this order:
    1) $VO3LK3R_HOME/01_SYSTEM if present and exists
    2) %USERPROFILE%\\Vo3lk3r\\01_SYSTEM (Windows) if exists
    3) <repo_root>/01_SYSTEM
    """

    if ssot_root_value and ssot_root_value != AUTO:
        return _as_abs_path(ssot_root_value, repo_root=repo_root)

    env_home = (os.environ.get("VO3LK3R_HOME") or "").strip()
    if env_home:
        candidate = (Path(env_home) / "01_SYSTEM").resolve()
        if candidate.exists():
            return candidate

    if os.name == "nt":
        # Optional global SSOT location for Windows users (no user-specific hardcoding).
        # Example: C:\Users\<you>\Vo3lk3r\01_SYSTEM
        try:
            candidate = (Path.home() / "Vo3lk3r" / "01_SYSTEM").resolve()
            if candidate.exists():
                return candidate
        except Exception:
            pass

    return (repo_root / "01_SYSTEM").resolve()


@dataclass(frozen=True)
class ConnectorConfigResolved:
    repo_root: Path
    enabled_connectors: list[str]
    ssot_root: Path
    inbox_by_connector: dict[str, Path]
    outbox_by_connector: dict[str, Path]
    zip_enabled: bool
    debug_paths: bool
    limit: int | None
    skip_processed: bool


def load_connector_config(
    *,
    config_path: str | None = None,
    cli_overrides: dict[str, Any] | None = None,
    repo_root: Path | None = None,
) -> ConnectorConfigResolved:
    """Load + resolve connector config.

    Merge precedence:
      CLI overrides > CONNECTOR_CONFIG.json > template defaults

    If config_path is None: uses default search path under 01_SYSTEM/base.
    """

    root = (repo_root.resolve() if repo_root else project_root())

    template_defaults = _builtin_template_defaults()
    template_path = _template_path(root)
    if template_path.exists():
        template_payload = _read_json_if_exists(template_path)
        template_defaults = _deep_merge(template_defaults, template_payload)

    cfg_path = _as_abs_path(config_path, repo_root=root) if config_path else default_config_path(root)
    local_payload = _read_json_if_exists(cfg_path)

    merged = _deep_merge(template_defaults, local_payload)
    if cli_overrides:
        merged = _deep_merge(merged, cli_overrides)

    enabled = merged.get("enabled_connectors")
    if not isinstance(enabled, list) or not all(isinstance(x, str) for x in enabled) or not enabled:
        enabled = ["telegram", "email"]

    paths = merged.get("paths") or {}
    if not isinstance(paths, dict):
        paths = {}

    ssot_value = paths.get("ssot_root")
    ssot_root = resolve_ssot_root(root, str(ssot_value) if isinstance(ssot_value, str) else None)

    inbox_map_raw = paths.get("inbox") if isinstance(paths.get("inbox"), dict) else {}
    outbox_map_raw = paths.get("outbox") if isinstance(paths.get("outbox"), dict) else {}

    inbox_by: dict[str, Path] = {}
    outbox_by: dict[str, Path] = {}
    for c in enabled:
        inbox_str = inbox_map_raw.get(c)
        outbox_str = outbox_map_raw.get(c)
        if isinstance(inbox_str, str) and inbox_str and inbox_str != AUTO:
            inbox_by[c] = _as_abs_path(inbox_str, repo_root=root)
        else:
            inbox_by[c] = (root / "data" / "inbox" / c).resolve()

        if isinstance(outbox_str, str) and outbox_str and outbox_str != AUTO:
            outbox_by[c] = _as_abs_path(outbox_str, repo_root=root)
        else:
            outbox_by[c] = (root / "data" / "outbox" / c).resolve()

    defaults = merged.get("defaults") if isinstance(merged.get("defaults"), dict) else {}

    zip_enabled = bool(defaults.get("zip", True))
    debug_paths = bool(defaults.get("debug_paths", False))
    skip_processed = bool(defaults.get("skip_processed", True))

    limit_raw = defaults.get("limit", 0)
    limit: int | None
    try:
        limit_int = int(limit_raw)
        limit = None if limit_int <= 0 else limit_int
    except Exception:
        limit = None

    return ConnectorConfigResolved(
        repo_root=root,
        enabled_connectors=[str(x) for x in enabled],
        ssot_root=ssot_root,
        inbox_by_connector=inbox_by,
        outbox_by_connector=outbox_by,
        zip_enabled=zip_enabled,
        debug_paths=debug_paths,
        limit=limit,
        skip_processed=skip_processed,
    )
