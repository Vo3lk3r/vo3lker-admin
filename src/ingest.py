from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable

from src.automation import run_automation
from src.evidence import write_manifest_for_primary

from src.connectors.base import Message, Result, now_iso
from src.connectors.email_mock import EmailMockConnector
from src.connectors.telegram_mock import TelegramMockConnector


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _ensure_dirs(*dirs: Path) -> None:
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _copy_if_exists(src: Path, dest: Path) -> None:
    if not src.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def _tags_from_text(text: str) -> set[str]:
    tags: set[str] = set()
    lower = text.lower()

    # Very simple deterministic heuristics (no NLP).
    if "#content_queue" in lower or "[tag:content_queue]" in lower:
        tags.add("content_queue")
    if "#legal_cases" in lower or "#legal_case" in lower or "[tag:legal_cases]" in lower:
        tags.add("legal_cases")

    return tags


def _append_register_row(register_csv: Path, row: dict[str, str]) -> None:
    register_csv.parent.mkdir(parents=True, exist_ok=True)

    exists = register_csv.exists()
    if not exists:
        # No guessing: create with provided columns.
        header = list(row.keys())
        with register_csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=header)
            w.writeheader()
            w.writerow(row)
        return

    # Validate header matches keys exactly; do not silently alter schema.
    with register_csv.open("r", newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        header = next(r, [])

    expected = list(row.keys())
    if header != expected:
        raise ValueError(
            f"Register header mismatch for {register_csv}. Expected {expected} but found {header}."
        )

    with register_csv.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=expected)
        w.writerow(row)


def _maybe_append_ssot(project_root: Path, message: Message) -> list[Path]:
    tags = _tags_from_text(message.body)
    if not tags:
        return []

    written: list[Path] = []
    registers_dir = (project_root / "01_SYSTEM" / "registers").resolve()

    if "content_queue" in tags:
        p = registers_dir / "content_queue.csv"
        row = {
            "content_id": message.message_id,
            "created_at": datetime.now().isoformat(),
            "status": "new",
            "channel": message.connector,
            "title": message.subject,
            "notes": f"ingest:{message.source_path.name}",
        }
        _append_register_row(p, row)
        written.append(p)

    if "legal_cases" in tags:
        p = registers_dir / "legal_cases.csv"
        row = {
            "case_id": message.message_id,
            "opened_at": datetime.now().isoformat(),
            "status": "new",
            "subject": message.subject,
            "notes": f"ingest:{message.source_path.name}",
        }
        _append_register_row(p, row)
        written.append(p)

    return written


def _latest_matching(dir_path: Path, glob_pattern: str) -> Path | None:
    items = sorted(dir_path.glob(glob_pattern), key=lambda p: p.stat().st_mtime)
    return items[-1] if items else None


def process_message(
    *,
    project_root: Path,
    connector_name: str,
    message: Message,
    zip_enabled: bool,
) -> Result:
    inbox_path = message.source_path
    outbox_base = (project_root / "data" / "outbox" / connector_name).resolve()

    outbox_dir = (outbox_base / message.message_id).resolve()
    _ensure_dirs(outbox_dir)

    processed_at = now_iso()

    # Persist message body as automation input
    work_dir = (project_root / "output" / "ingest" / connector_name / message.message_id).resolve()
    _ensure_dirs(work_dir)

    input_file = work_dir / "input.txt"
    _write_text(input_file, message.body)

    artifacts: list[Path] = []
    error: str | None = None
    status = "ok"

    # Deterministic skip for invalid UTF-8 inbox payloads
    if (not message.body) and ("invalid utf-8" in message.subject.lower()):
        response_path = outbox_dir / "response.json"
        response = {
            "schema_version": "1.0",
            "connector": connector_name,
            "message_id": message.message_id,
            "received_at": message.received_at_iso,
            "processed_at": processed_at,
            "source": str(inbox_path),
            "work_dir": str(work_dir),
            "status": "skipped",
            "error": "invalid_utf8",
        }
        response_path.write_text(json.dumps(response, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        manifest_path, manifest_sha_path = write_manifest_for_primary(
            primary_path=response_path,
            artifacts=[response_path],
            context={
                "pipeline": "ingest",
                "connector": connector_name,
                "message_id": message.message_id,
            },
            schema_version="1.0",
        )
        return Result(
            connector=connector_name,
            message_id=message.message_id,
            status="skipped",
            processed_at_iso=processed_at,
            outbox_dir=outbox_dir,
            artifacts=tuple([response_path, manifest_path, manifest_sha_path]),
            error="invalid_utf8",
        )

    try:
        # Run the existing automation pipeline.
        rc = run_automation(
            project_root=project_root,
            input_path_str=str(input_file),
            output_dir_str=str(work_dir),
            zip_enabled=bool(zip_enabled),
        )
        if rc != 0:
            raise RuntimeError(f"automation returned non-zero: {rc}")

        report = _latest_matching(work_dir, "report_*.txt")
        if report:
            artifacts.append(report)
            # include manifests next to report
            artifacts.append(report.parent / f"{report.stem}.manifest.json")
            artifacts.append(report.parent / f"{report.stem}.manifest.sha256")

        if zip_enabled and report:
            zip_path = report.with_suffix(".zip")
            if zip_path.exists():
                artifacts.append(zip_path)

        # Always include input + its manifest pair
        artifacts.append(input_file)
        artifacts.append(input_file.parent / f"{input_file.stem}.manifest.json")
        artifacts.append(input_file.parent / f"{input_file.stem}.manifest.sha256")

        # SSOT append heuristic
        artifacts.extend(_maybe_append_ssot(project_root, message))

        # Write response summary into outbox
        response = {
            "schema_version": "1.0",
            "connector": connector_name,
            "message_id": message.message_id,
            "received_at": message.received_at_iso,
            "processed_at": processed_at,
            "source": str(inbox_path),
            "work_dir": str(work_dir),
            "status": "ok",
            "artifacts": [str(p) for p in artifacts if p.exists()],
        }

        response_path = outbox_dir / "response.json"
        response_path.write_text(json.dumps(response, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        # Copy primary artifacts into outbox (for sharing)
        copied: list[Path] = []
        for p in artifacts:
            if not p.exists():
                continue
            dest = outbox_dir / p.name
            _copy_if_exists(p, dest)
            if dest.exists():
                copied.append(dest)

        # Evidence for the outbox response itself (plus any copied artifacts)
        manifest_path, manifest_sha_path = write_manifest_for_primary(
            primary_path=response_path,
            artifacts=[response_path, *copied],
            context={
                "pipeline": "ingest",
                "connector": connector_name,
                "message_id": message.message_id,
            },
            schema_version="1.0",
        )

        return Result(
            connector=connector_name,
            message_id=message.message_id,
            status=status,
            processed_at_iso=processed_at,
            outbox_dir=outbox_dir,
            artifacts=tuple([response_path, manifest_path, manifest_sha_path, *copied]),
            error=None,
        )

    except Exception as e:
        status = "fail"
        error = str(e)

        response_path = outbox_dir / "response.json"
        response = {
            "schema_version": "1.0",
            "connector": connector_name,
            "message_id": message.message_id,
            "received_at": message.received_at_iso,
            "processed_at": processed_at,
            "source": str(inbox_path),
            "work_dir": str(work_dir),
            "status": status,
            "error": error,
        }
        response_path.write_text(json.dumps(response, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        manifest_path, manifest_sha_path = write_manifest_for_primary(
            primary_path=response_path,
            artifacts=[response_path],
            context={
                "pipeline": "ingest",
                "connector": connector_name,
                "message_id": message.message_id,
            },
            schema_version="1.0",
        )

        return Result(
            connector=connector_name,
            message_id=message.message_id,
            status=status,
            processed_at_iso=processed_at,
            outbox_dir=outbox_dir,
            artifacts=tuple([response_path, manifest_path, manifest_sha_path]),
            error=error,
        )


def run_ingest_once(
    *,
    project_root: Path | None = None,
    connectors: Iterable[str] = ("telegram", "email"),
    zip_enabled: bool = True,
) -> list[Result]:
    root = project_root.resolve() if project_root else _project_root()

    available = {
        "telegram": TelegramMockConnector(),
        "email": EmailMockConnector(),
    }

    results: list[Result] = []

    for name in connectors:
        if name not in available:
            raise ValueError(f"Unknown connector: {name}. Supported: {sorted(available.keys())}")

        connector = available[name]
        inbox = connector.inbox_dir(root)
        outbox = connector.outbox_dir(root)
        _ensure_dirs(inbox, outbox)

        for msg in connector.list_messages(root):
            res = process_message(project_root=root, connector_name=name, message=msg, zip_enabled=zip_enabled)
            results.append(res)
            connector.mark_processed(msg, root)

    return results


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ingest")
    p.add_argument(
        "--connectors",
        default="telegram,email",
        help="Comma-separated connectors to process (telegram,email).",
    )
    p.add_argument(
        "--no-zip",
        action="store_true",
        help="Disable ZIP creation in the automation pipeline.",
    )
    return p


def main() -> None:
    args = build_parser().parse_args()

    connectors = [c.strip() for c in str(args.connectors).split(",") if c.strip()]
    results = run_ingest_once(connectors=connectors, zip_enabled=(not args.no_zip))

    def _result_to_jsonable(r: Result) -> dict:
        return {
            "connector": r.connector,
            "message_id": r.message_id,
            "status": r.status,
            "processed_at_iso": r.processed_at_iso,
            "outbox_dir": str(r.outbox_dir),
            "artifacts": [str(p) for p in r.artifacts],
            "error": r.error,
        }

    out = {
        "schema_version": "1.0",
        "generated_at": datetime.now().isoformat(),
        "results": [_result_to_jsonable(r) for r in results],
    }

    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
