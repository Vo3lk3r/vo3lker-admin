from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_FILE = ROOT / "01_CORE" / "prompt_registry" / "registry.json"
VERSIONS_DIR = ROOT / "01_CORE" / "prompt_registry" / "versions"
SNAPSHOT_ROOT = ROOT / "04_OUTPUT" / "prompts_snapshot"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "prompt_registry.log"
GUARDIAN_POLICY = ROOT / "01_CORE" / "guardian" / "guardian_policy.json"

SCAN_ROOTS = [
    ROOT / "01_CORE",
    ROOT / "docs",
]
INCLUDE_SUFFIXES = {".md", ".txt"}
DEFAULT_PROTECTED = {"01_SYSTEM\\SECRETS", ".git", ".env", "id_rsa", "*.pem"}
SECRET_NAME_PATTERNS = (".env", "id_rsa", ".pem")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime | None = None) -> str:
    value = dt or _now()
    return value.astimezone(timezone.utc).isoformat()


def _stamp() -> str:
    return _now().strftime("%Y%m%d_%H%M%S")


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def _append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _log(event: str, payload: dict[str, Any]) -> None:
    _append_jsonl(LOG_FILE, {"time": _iso(), "event": event, "payload": payload})


def _safe_rel(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("/", "\\")


def _is_secret_like(path: Path) -> bool:
    low = path.name.lower()
    if low == ".env" or low.startswith(".env."):
        return True
    if low == "id_rsa" or low.endswith(".pem"):
        return True
    return any(p in low for p in SECRET_NAME_PATTERNS)


def _load_protected_patterns() -> set[str]:
    policy = _read_json(GUARDIAN_POLICY, {})
    protected = set(DEFAULT_PROTECTED)
    if isinstance(policy, dict):
        items = policy.get("protected_paths", [])
        if isinstance(items, list):
            for item in items:
                txt = str(item).strip()
                if txt:
                    protected.add(txt.replace("/", "\\"))
    return protected


def _matches_protected(rel_path: str, patterns: set[str]) -> bool:
    normalized = rel_path.replace("/", "\\")
    low = normalized.lower()
    for pat in patterns:
        p = pat.replace("/", "\\").lower()
        if "*" in p:
            if fnmatch.fnmatch(low, p):
                return True
        else:
            if low == p or low.startswith(p + "\\"):
                return True
    return False


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _prompt_id(rel_path: str) -> str:
    short = hashlib.sha256(rel_path.encode("utf-8")).hexdigest()[:12].upper()
    return f"PROMPT-{short}"


def _derive_tags(rel_path: str) -> list[str]:
    low = rel_path.lower().replace("\\", "/")
    tags: list[str] = []
    if low.startswith("01_core/"):
        tags.append("core")
    if low.startswith("docs/"):
        tags.append("docs")
    for token in ["guardian", "agent", "pipeline", "control", "prompt", "release", "report"]:
        if token in low and token not in tags:
            tags.append(token)
    return tags


def _discover_prompt_files() -> list[Path]:
    protected = _load_protected_patterns()
    found: list[Path] = []
    for root in SCAN_ROOTS:
        if not root.exists() or not root.is_dir():
            continue
        for file in root.rglob("*"):
            if not file.is_file():
                continue
            if file.suffix.lower() not in INCLUDE_SUFFIXES:
                continue
            try:
                resolved = file.resolve(strict=True)
            except FileNotFoundError:
                continue
            try:
                resolved.relative_to(ROOT.resolve(strict=False))
            except ValueError:
                continue
            rel = _safe_rel(resolved)
            if _matches_protected(rel, protected):
                continue
            if _is_secret_like(resolved):
                continue
            found.append(resolved)

    unique: list[Path] = []
    seen: set[str] = set()
    for file in sorted(found, key=lambda p: _safe_rel(p).lower()):
        rel = _safe_rel(file).lower()
        if rel in seen:
            continue
        seen.add(rel)
        unique.append(file)
    return unique


def sync_prompts() -> dict[str, Any]:
    prompts = _discover_prompt_files()
    stamp = _stamp()
    snapshot_dir = SNAPSHOT_ROOT / stamp
    snapshot_dir.mkdir(parents=True, exist_ok=False)
    VERSIONS_DIR.mkdir(parents=True, exist_ok=True)

    entries: list[dict[str, Any]] = []
    copied = 0

    for file in prompts:
        rel = _safe_rel(file)
        prompt_id = _prompt_id(rel)
        sha = _sha256_file(file)

        snapshot_target = (snapshot_dir / rel).resolve(strict=False)
        snapshot_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file, snapshot_target)

        version_dir = VERSIONS_DIR / prompt_id
        version_dir.mkdir(parents=True, exist_ok=True)
        version_file = version_dir / f"{stamp}.md"
        text = file.read_text(encoding="utf-8", errors="replace")
        version_file.write_text(text, encoding="utf-8")

        entries.append(
            {
                "id": prompt_id,
                "path": rel,
                "sha256": sha,
                "updated_at": _iso(),
                "tags": _derive_tags(rel),
            }
        )
        copied += 1

    payload = {
        "updated_at": _iso(),
        "snapshot": str(snapshot_dir),
        "entries": entries,
    }
    _write_json(REGISTRY_FILE, payload)

    result = {
        "ok": True,
        "snapshot_dir": str(snapshot_dir),
        "entries_count": len(entries),
        "copied_files": copied,
        "registry": str(REGISTRY_FILE),
    }
    _log("prompt_registry_sync", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync VO3LK3R prompt registry and snapshots")
    parser.parse_args()
    try:
        result = sync_prompts()
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0
    except Exception as exc:
        error = {"ok": False, "error": str(exc)}
        _log("prompt_registry_sync_failed", error)
        print(json.dumps(error, ensure_ascii=True, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
