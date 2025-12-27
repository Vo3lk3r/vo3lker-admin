from __future__ import annotations

import argparse
import hashlib
import logging
from datetime import datetime
from pathlib import Path

from .config import project_root, resolve_ssot_root
from .ssot_csv import append_row, ensure_register, read_schema_required, update_row_by_pk

logger = logging.getLogger(__name__)


def _now_iso_seconds() -> str:
    return datetime.now().replace(microsecond=0).isoformat()


def _parse_due_date(value: str | None) -> str:
    if value is None:
        return ""
    value = value.strip()
    if not value:
        return ""
    parts = value.split("-")
    if len(parts) != 3 or any(not p.isdigit() for p in parts):
        raise ValueError("due must be YYYY-MM-DD or empty")
    if len(parts[0]) != 4 or len(parts[1]) != 2 or len(parts[2]) != 2:
        raise ValueError("due must be YYYY-MM-DD or empty")
    return value


def _short_hash(parts: list[str]) -> str:
    canonical = "|".join([p.strip() for p in parts])
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:8]


def _resolve_schema_path(repo_root: Path, ssot_root: Path, stem: str) -> Path:
    candidate = (ssot_root / "schemas" / f"{stem}.schema.json").resolve()
    if candidate.exists():
        return candidate
    return (repo_root / "01_SYSTEM" / "schemas" / f"{stem}.schema.json").resolve()


def add_task(
    *,
    ssot_root: Path,
    priority: str,
    area: str,
    title: str,
    due_date: str,
    source_ref: str,
    notes: str,
    upsert: bool,
) -> tuple[str, Path, bool]:
    repo_root = project_root()
    ssot_root = ssot_root.resolve()

    schema_path = _resolve_schema_path(repo_root, ssot_root, "tasks")
    required = read_schema_required(schema_path=schema_path)
    ensure_register(ssot_root=ssot_root, name="tasks", header_list=required)

    date_for_id = (due_date or datetime.now().strftime("%Y-%m-%d")).replace("-", "")
    task_id = f"task_{date_for_id}_{_short_hash([priority, area, title, due_date, source_ref])}"

    row = {
        "task_id": task_id,
        "created_at": _now_iso_seconds(),
        "due_date": due_date,
        "priority": priority,
        "area": area,
        "title": title,
        "status": "new",
        "source_ref": source_ref,
        "notes": notes,
    }

    csv_path, _pk, wrote = append_row(ssot_root=ssot_root, name="tasks", row_dict=row, upsert=upsert)
    return task_id, csv_path, wrote


def mark_done(*, ssot_root: Path, task_id: str) -> tuple[Path, bool]:
    return update_row_by_pk(ssot_root=ssot_root, name="tasks", pk_value=task_id, updates={"status": "done"})


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m src.tasks", description="SSOT task register helper")
    p.add_argument("--ssot-root", default=None, help="SSOT root path (default: auto)")

    sub = p.add_subparsers(dest="cmd", required=True)

    add = sub.add_parser("add", help="Append a task")
    add.add_argument("--priority", required=True, choices=["P0", "P1", "P2"])
    add.add_argument(
        "--area",
        required=True,
        choices=["legal", "content", "product", "finance", "tech", "ops"],
    )
    add.add_argument("--title", required=True)
    add.add_argument("--due", default="", help="Due date (YYYY-MM-DD) or empty")
    add.add_argument("--source", required=True, help="source_ref (msg_id / case_id / content_id)")
    add.add_argument("--notes", default="")
    add.add_argument("--upsert", action="store_true", help="Upsert when task_id already exists")

    done = sub.add_parser("done", help="Mark a task as done")
    done.add_argument("--id", required=True, help="task_id")

    return p


def main() -> int:
    args = build_parser().parse_args()

    repo_root = project_root()
    ssot_root = resolve_ssot_root(repo_root, args.ssot_root)

    if args.cmd == "add":
        due_date = _parse_due_date(args.due)
        task_id, csv_path, wrote = add_task(
            ssot_root=ssot_root,
            priority=str(args.priority),
            area=str(args.area),
            title=str(args.title),
            due_date=due_date,
            source_ref=str(args.source),
            notes=str(args.notes),
            upsert=bool(args.upsert),
        )
        status = "upserted" if (wrote and args.upsert) else ("written" if wrote else "skipped")
        logger.info("[OK] %s: %s -> %s", status, task_id, csv_path)
        return 0

    if args.cmd == "done":
        csv_path, ok = mark_done(ssot_root=ssot_root, task_id=str(args.id))
        if not ok:
            logger.error("ERROR: task_id not found: %s", args.id)
            return 2
        logger.info("[OK] done: %s -> %s", args.id, csv_path)
        return 0

    raise SystemExit(f"unknown command: {args.cmd}")


if __name__ == "__main__":
    raise SystemExit(main())
