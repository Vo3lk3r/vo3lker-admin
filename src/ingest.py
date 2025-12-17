from __future__ import annotations

import argparse
import csv
import hashlib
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


DOMAIN_TAGS = ("LEGAL", "CONTENT", "PRODUCT", "AFF", "OPS", "FIN")
ACTION_TAGS = ("NEW", "UPDATE", "CLOSE")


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


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parse_tag_kv(tags_raw: tuple[str, ...]) -> dict[str, str]:
    kv: dict[str, str] = {}
    for t in tags_raw:
        if ":" not in t:
            continue
        k, v = t.split(":", 1)
        k = k.strip().upper()
        v = v.strip().upper()
        if k:
            kv[k] = v
    return kv


def _domain_from_tags(tags_raw: tuple[str, ...]) -> str:
    tags_norm = [t.strip().upper() for t in tags_raw if t.strip()]
    found = [t for t in tags_norm if (":" not in t) and (t in DOMAIN_TAGS)]
    if len(found) != 1:
        raise ValueError(
            f"Expected exactly one domain tag among {DOMAIN_TAGS}, got: {found} (raw={list(tags_raw)})"
        )
    return found[0]


def _action_from_tags(tags_raw: tuple[str, ...]) -> str | None:
    tags_norm = [t.strip().upper() for t in tags_raw if t.strip()]
    found = [t for t in tags_norm if (":" not in t) and (t in ACTION_TAGS)]
    if not found:
        return None
    # If multiple are present, pick the first deterministically.
    return found[0]


def _get_header_value(header: dict[str, str], *keys: str) -> str:
    for key in keys:
        v = (header.get(key) or "").strip()
        if v:
            return v
    return ""


def _now_iso_seconds() -> str:
    return datetime.now().isoformat(timespec="seconds")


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


def _require_header_id_for_action(action: str, header: dict[str, str]) -> str:
    if action not in ("UPDATE", "CLOSE"):
        return ""
    cid = (header.get("CASE_ID") or "").strip()
    generic = (header.get("ID") or "").strip()
    if cid:
        return cid
    if generic:
        return generic
    raise ValueError(f"{action} requires header ID or CASE_ID")


def _register_row_for_domain(
    *,
    project_root: Path,
    domain: str,
    action: str,
    message: Message,
    primary_artifact: Path,
) -> tuple[Path, dict[str, str]]:
    registers_dir = (project_root / "01_SYSTEM" / "registers").resolve()
    registers_dir.mkdir(parents=True, exist_ok=True)

    now = _now_iso_seconds()

    status_map = {"NEW": "new", "UPDATE": "update", "CLOSE": "closed"}
    status = (message.header.get("STATUS") or "").strip() or status_map.get(action, "new")

    source = _get_header_value(message.header, "SOURCE") or str(message.source_path.resolve())
    artifact_path = str(primary_artifact.resolve())
    title = _get_header_value(message.header, "TITLE")

    if domain == "LEGAL":
        p = registers_dir / "legal_cases.csv"
        case_id = (_get_header_value(message.header, "CASE_ID", "ID") or message.message_id).strip()
        row = {
            "id": case_id,
            "created_at": now if action == "NEW" else "",
            "updated_at": now,
            "priority": _get_header_value(message.header, "PRIORITY"),
            "deadline": _get_header_value(message.header, "DEADLINE"),
            "authority": _get_header_value(message.header, "AUTHORITY"),
            "aktenzeichen": _get_header_value(message.header, "AKTENZEICHEN"),
            "doc_type": _get_header_value(message.header, "DOC_TYPE", "DOCTYPE"),
            "status": status,
            "title": title or message.subject,
            "source": source,
            "artifact_path": artifact_path,
        }
        return p, row

    if domain == "CONTENT":
        p = registers_dir / "content_queue.csv"
        content_id = (_get_header_value(message.header, "ID", "CONTENT_ID") or message.message_id).strip()
        row = {
            "id": content_id,
            "created_at": now if action == "NEW" else "",
            "updated_at": now,
            "priority": _get_header_value(message.header, "PRIORITY"),
            "due": _get_header_value(message.header, "DUE"),
            "platform": _get_header_value(message.header, "PLATFORM"),
            "format": _get_header_value(message.header, "FORMAT"),
            "length": _get_header_value(message.header, "LENGTH"),
            "status": status,
            "title": title or message.subject,
            "source": source,
            "artifact_path": artifact_path,
        }
        return p, row

    if domain == "PRODUCT":
        p = registers_dir / "products.csv"
        product_id = (_get_header_value(message.header, "ID", "PRODUCT_ID") or message.message_id).strip()
        row = {
            "id": product_id,
            "created_at": now if action == "NEW" else "",
            "updated_at": now,
            "version": _get_header_value(message.header, "VERSION"),
            "price": _get_header_value(message.header, "PRICE"),
            "market": _get_header_value(message.header, "MARKET"),
            "status": status,
            "title": title or _get_header_value(message.header, "NAME") or message.subject,
            "source": source,
            "artifact_path": artifact_path,
        }
        return p, row

    if domain == "AFF":
        p = registers_dir / "affiliates.csv"
        affiliate_id = (_get_header_value(message.header, "ID") or message.message_id).strip()
        row = {
            "id": affiliate_id,
            "created_at": now if action == "NEW" else "",
            "updated_at": now,
            "network": _get_header_value(message.header, "NETWORK"),
            "offer": _get_header_value(message.header, "OFFER"),
            "url": _get_header_value(message.header, "URL"),
            "tracking_id": _get_header_value(message.header, "TRACKING_ID"),
            "disclosure": _get_header_value(message.header, "DISCLOSURE"),
            "status": status,
            "title": title or message.subject,
            "source": source,
            "artifact_path": artifact_path,
        }
        return p, row

    raise ValueError(f"Unknown domain: {domain}")


def _write_register_entry(
    *,
    project_root: Path,
    domain: str,
    action: str,
    message: Message,
    primary_artifact: Path,
) -> Path:
    # For UPDATE/CLOSE, enforce explicit ID/CASE_ID presence.
    _require_header_id_for_action(action, message.header)

    register_csv, row = _register_row_for_domain(
        project_root=project_root,
        domain=domain,
        action=action,
        message=message,
        primary_artifact=primary_artifact,
    )

    _append_register_row(register_csv, row)
    return register_csv


def _render_pdf_from_body(*, pdf_path: Path, title: str, body: str) -> None:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas
    except Exception as e:
        raise RuntimeError(f"PDF requested but reportlab not available: {e}")

    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    width, height = A4
    x = 15 * mm
    y = height - 20 * mm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(x, y, title[:120])
    y -= 10 * mm
    c.setFont("Helvetica", 10)

    for line in body.splitlines() or [""]:
        if y < 15 * mm:
            c.showPage()
            y = height - 20 * mm
            c.setFont("Helvetica", 10)
        c.drawString(x, y, line[:160])
        y -= 5 * mm

    c.save()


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

    tags_raw = tuple(message.tags or ())
    tag_kv = _parse_tag_kv(tags_raw)
    domain: str
    action: str | None
    try:
        domain = _domain_from_tags(tags_raw)
        action = _action_from_tags(tags_raw)
    except Exception as e:
        response_path = outbox_dir / "response.json"
        response = {
            "schema_version": "1.0",
            "connector": connector_name,
            "message_id": message.message_id,
            "received_at": message.received_at_iso,
            "processed_at": processed_at,
            "source": str(inbox_path),
            "status": "fail",
            "error": str(e),
            "tags": list(tags_raw),
            "header": dict(message.header or {}),
        }
        response_path.write_text(json.dumps(response, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        manifest_path, manifest_sha_path = write_manifest_for_primary(
            primary_path=response_path,
            artifacts=[response_path],
            context={
                "pipeline": "ingest",
                "connector": connector_name,
                "message_id": message.message_id,
                "tagging_spec": "v1.0",
                "tags": list(tags_raw),
                "header": dict(message.header or {}),
                "body_sha256": _sha256_text(message.body or ""),
                "attachments": [
                    {"name": a.name, "path": str(a.path), "exists": a.path.exists()}
                    for a in (message.attachments or ())
                ],
            },
            schema_version="1.0",
        )
        return Result(
            connector=connector_name,
            message_id=message.message_id,
            status="fail",
            processed_at_iso=processed_at,
            outbox_dir=outbox_dir,
            artifacts=tuple([response_path, manifest_path, manifest_sha_path]),
            error=str(e),
        )

    tokens = [t.upper() for t in tags_raw if ":" not in t]
    out_mode = tag_kv.get("OUT", "")
    pdf_requested = ("PDF" in tokens) or (out_mode == "PDF")
    export_requested = ("EXPORT" in tokens) or (out_mode == "EXPORT")
    zip_requested = bool(zip_enabled) or ("ZIP" in tokens) or (out_mode == "ZIP") or export_requested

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
        # Run the existing automation pipeline (domain handlers can specialize later).
        rc = run_automation(
            project_root=project_root,
            input_path_str=str(input_file),
            output_dir_str=str(work_dir),
            zip_enabled=zip_requested,
        )
        if rc != 0:
            raise RuntimeError(f"automation returned non-zero: {rc}")

        report = _latest_matching(work_dir, "report_*.txt")
        if report:
            artifacts.append(report)
            # include manifests next to report
            artifacts.append(report.parent / f"{report.stem}.manifest.json")
            artifacts.append(report.parent / f"{report.stem}.manifest.sha256")

        if zip_requested and report:
            zip_path = report.with_suffix(".zip")
            if zip_path.exists():
                artifacts.append(zip_path)

        # Always include input + its manifest pair
        artifacts.append(input_file)
        artifacts.append(input_file.parent / f"{input_file.stem}.manifest.json")
        artifacts.append(input_file.parent / f"{input_file.stem}.manifest.sha256")

        # Optional PDF output
        pdf_path: Path | None = None
        if pdf_requested:
            pdf_path = work_dir / f"{message.message_id}.pdf"
            _render_pdf_from_body(pdf_path=pdf_path, title=f"{domain}: {message.subject}", body=message.body)
            artifacts.append(pdf_path)

        # Determine primary artifact for register + response
        primary_artifact: Path | None = None
        if out_mode == "PDF" and pdf_path and pdf_path.exists():
            primary_artifact = pdf_path
        elif out_mode == "ZIP" and report:
            zp = report.with_suffix(".zip")
            if zp.exists():
                primary_artifact = zp
        elif report:
            primary_artifact = report
        elif pdf_path and pdf_path.exists():
            primary_artifact = pdf_path
        else:
            primary_artifact = input_file

        # Register writes (#NEW/#UPDATE/#CLOSE)
        if action:
            reg_path = _write_register_entry(
                project_root=project_root,
                domain=domain,
                action=action,
                message=message,
                primary_artifact=primary_artifact,
            )
            artifacts.append(reg_path)

        # Optional export output
        export_dir: Path | None = None
        if export_requested:
            export_dir = (project_root / "output" / "export" / connector_name / message.message_id).resolve()
            _ensure_dirs(export_dir)
            dest = export_dir / primary_artifact.name
            _copy_if_exists(primary_artifact, dest)
            if dest.exists():
                artifacts.append(dest)

        # Write response summary into outbox
        response = {
            "schema_version": "1.0",
            "connector": connector_name,
            "message_id": message.message_id,
            "received_at": message.received_at_iso,
            "processed_at": processed_at,
            "source": str(inbox_path),
            "work_dir": str(work_dir),
            "tagging_spec": "v1.0",
            "tags": list(tags_raw),
            "header": dict(message.header or {}),
            "domain": domain,
            "action": action,
            "out": out_mode or None,
            "primary_artifact": str(primary_artifact) if primary_artifact else None,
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
                "tagging_spec": "v1.0",
                "tags": list(tags_raw),
                "header": dict(message.header or {}),
                "body_sha256": _sha256_text(message.body or ""),
                "attachments": [
                    {"name": a.name, "path": str(a.path), "exists": a.path.exists()}
                    for a in (message.attachments or ())
                ],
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
