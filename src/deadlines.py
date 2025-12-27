from __future__ import annotations

import argparse
import hashlib
import logging
from datetime import datetime
from pathlib import Path

from .ssot_csv import append_row, update_row_by_pk

logger = logging.getLogger(__name__)


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _deadline_id(*, due_date: str, area: str, priority: str, title: str, source_ref: str) -> str:
    canonical = "|".join(
        [
            due_date.strip(),
            area.strip().lower(),
            priority.strip().upper(),
            title.strip(),
            source_ref.strip(),
        ]
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def _resolve_ssot_root(arg: str) -> Path:
    root = _project_root()
    p = Path(arg)
    return (p if p.is_absolute() else (root / p)).resolve()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m src.deadlines", description="SSOT deadlines engine")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="Add (or upsert) a deadline")
    a.add_argument("--ssot-root", required=True)
    a.add_argument("--due", required=True, help="YYYY-MM-DD")
    a.add_argument("--area", required=True, choices=["legal", "finance", "content", "product", "tech", "ops"])
    a.add_argument("--priority", required=True, choices=["P0", "P1", "P2"])
    a.add_argument("--title", required=True)
    a.add_argument("--source", required=True, dest="source_ref")
    a.add_argument("--notes", default="")

    d = sub.add_parser("done", help="Mark a deadline as done")
    d.add_argument("--ssot-root", required=True)
    d.add_argument("--id", required=True, dest="deadline_id")

    c = sub.add_parser("cancel", help="Mark a deadline as cancelled")
    c.add_argument("--ssot-root", required=True)
    c.add_argument("--id", required=True, dest="deadline_id")

    return p


def cmd_add(args: argparse.Namespace) -> int:
    ssot_root = _resolve_ssot_root(str(args.ssot_root))

    due_date = str(args.due).strip()
    area = str(args.area).strip()
    priority = str(args.priority).strip()
    title = str(args.title).strip()
    source_ref = str(args.source_ref).strip()
    notes = str(args.notes or "").strip()

    did = _deadline_id(due_date=due_date, area=area, priority=priority, title=title, source_ref=source_ref)

    now_iso = datetime.now().isoformat()

    csv_path, _, wrote = append_row(
        ssot_root=ssot_root,
        name="deadlines",
        row_dict={
            "deadline_id": did,
            "created_at": now_iso,
            "due_date": due_date,
            "area": area,
            "priority": priority,
            "title": title,
            "source_ref": source_ref,
            "status": "open",
            "notes": notes,
        },
        upsert=False,
    )

    if wrote:
        logger.info("[OK] added: %s -> %s", did, csv_path)
    else:
        logger.warning("[SKIP] exists: %s -> %s", did, csv_path)

    return 0


def cmd_set_status(args: argparse.Namespace, status: str) -> int:
    ssot_root = _resolve_ssot_root(str(args.ssot_root))
    did = str(args.deadline_id).strip()

    csv_path, ok = update_row_by_pk(
        ssot_root=ssot_root,
        name="deadlines",
        pk_value=did,
        updates={"status": status},
    )

    if not ok:
        raise SystemExit(f"Deadline id not found: {did} in {csv_path}")

    logger.info("[OK] status=%s: %s -> %s", status, did, csv_path)
    return 0


def main() -> int:
    args = build_parser().parse_args()

    if args.cmd == "add":
        return cmd_add(args)
    if args.cmd == "done":
        return cmd_set_status(args, "done")
    if args.cmd == "cancel":
        return cmd_set_status(args, "cancelled")

    raise SystemExit(f"Unknown command: {args.cmd}")


if __name__ == "__main__":
    raise SystemExit(main())
