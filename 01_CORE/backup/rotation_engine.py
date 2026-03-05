from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BACKUP_DIR = ROOT / "04_OUTPUT" / "backups"
INDEX_FILE = ROOT / "01_CORE" / "backup" / "backup_index.json"
BACKUP_LOG = ROOT / "01_CORE" / "monitoring" / "logs" / "backup.log"
KEEP_LAST_DEFAULT = 10


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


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


def _log(event: str, payload: dict[str, Any]) -> None:
    BACKUP_LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"time": _now_iso8601(), "event": event, "payload": payload}
    with BACKUP_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _list_backups() -> list[Path]:
    if not BACKUP_DIR.exists():
        return []
    return sorted(BACKUP_DIR.glob("backup_*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)


def rotate_backups(keep_last_backups: int = KEEP_LAST_DEFAULT) -> dict[str, Any]:
    keep = max(1, int(keep_last_backups))
    backups = _list_backups()
    to_keep = backups[:keep]
    to_delete = backups[keep:]

    deleted: list[str] = []
    for backup in to_delete:
        try:
            backup.unlink()
            deleted.append(str(backup))
        except FileNotFoundError:
            continue

    index = {
        "keep_last_backups": keep,
        "updated_at": _now_iso8601(),
        "backups": [
            {
                "file": str(path),
                "name": path.name,
                "size": path.stat().st_size,
                "last_modified": datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat(),
            }
            for path in to_keep
        ],
        "deleted": deleted,
    }
    _write_json(INDEX_FILE, index)

    result = {
        "status": "ok",
        "keep_last_backups": keep,
        "kept": len(to_keep),
        "deleted": len(deleted),
    }
    _log("backup_rotation", {**result, "deleted_files": deleted})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="VO3LK3R Backup Rotation Engine")
    parser.add_argument("--keep", type=int, default=KEEP_LAST_DEFAULT, help="How many latest backups to keep")
    args = parser.parse_args()

    result = rotate_backups(keep_last_backups=args.keep)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
