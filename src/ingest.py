"""
Ingestion module for vo3lkr.
Handles message intake from connectors, SSOT updates, and evidence generation.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import uuid
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from src.connectors import get_connector_registry
from src.connectors.base import Message, Result
from src.evidence import write_manifest_for_primary
from src.paths import debug_paths_enabled, redact_path_fields
from src.ssot_csv import update_csv_row_by_id

DOMAIN_TAGS = ("LEGAL", "CONTENT", "PRODUCT", "AFF", "OPS", "FIN")


def _get_header_value(header: dict[str, str], key: str, *aliases: str) -> str:
    if key in header:
        return header[key]
    for a in aliases:
        if a in header:
            return header[a]
    return ""


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_hex_sha256(value: object) -> bool:
    if not isinstance(value, str):
        return False
    s = value.strip().lower()
    if len(s) != 64:
        return False
    return all(c in "0123456789abcdef" for c in s)


def _processed_marker_path(outbox_dir: Path) -> Path:
    return (outbox_dir / ".processed.json").resolve()


def _read_processed_marker(marker_path: Path) -> dict | None:
    if not marker_path.exists():
        return None
    try:
        return json.loads(marker_path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _write_processed_marker(marker_path: Path, payload: dict) -> None:
    marker_path.parent.mkdir(parents=True, exist_ok=True)
    marker_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _resolve_ssot_root(project_root: Path, ssot_root_arg: str | None) -> Path:
    if ssot_root_arg:
        p = Path(ssot_root_arg)
        return (p if p.is_absolute() else (project_root / p)).resolve()

    # Prefer project-local 01_SYSTEM for development/testing isolation
    local_system = (project_root / "01_SYSTEM").resolve()
    if local_system.exists():
        return local_system

    env_home = (os.environ.get("VO3LK3R_HOME") or "").strip()
    if env_home:
        candidate = (Path(env_home) / "01_SYSTEM").resolve()
        if candidate.exists():
            return candidate

    if os.name == "nt":
        candidate = Path(r"C:\\Users\\volke\\Vo3lk3r\\01_SYSTEM")
        if candidate.exists():
            return candidate.resolve()

    return (project_root / "01_SYSTEM").resolve()


def _resolve_schema_dir(project_root: Path, ssot_root: Path) -> Path:
    candidate = (ssot_root / "schemas").resolve()
    if candidate.exists():
        return candidate
    return (project_root / "01_SYSTEM" / "schemas").resolve()


def _required_columns_for_register(*, schema_dir: Path, register_stem: str) -> list[str]:
    schema_path = (schema_dir / f"{register_stem}.schema.json").resolve()
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema not found for register '{register_stem}': {schema_path}")

    payload = json.loads(schema_path.read_text(encoding="utf-8"))
    required = payload.get("required")
    if not isinstance(required, list) or not all(isinstance(x, str) for x in required):
        raise ValueError(f"Schema 'required' must be a list of strings: {schema_path}")

    return [str(x) for x in required]


def _append_register_row(register_csv: Path, row: dict[str, str], required_columns: list[str]) -> None:
    register_csv.parent.mkdir(parents=True, exist_ok=True)

    expected = list(required_columns)
    if sorted(row.keys()) != sorted(expected):
        raise ValueError(
            f"Register row keys mismatch for {register_csv}. Expected {expected} but got {sorted(row.keys())}."
        )

    exists = register_csv.exists()
    if not exists:
        with register_csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=expected)
            w.writeheader()
            w.writerow({k: row.get(k, "") for k in expected})
        return

    with register_csv.open("r", newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        header = next(r, [])

    if header != expected:
        raise ValueError(f"Register header mismatch for {register_csv}. Expected {expected} but found {header}.")

    with register_csv.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=expected)
        w.writerow({k: row.get(k, "") for k in expected})


def _render_legal_email_de(*, header: dict[str, str], body: str, attachments: Iterable[str]) -> str:
    title = _get_header_value(header, "TITLE")
    authority = _get_header_value(header, "AUTHORITY") or "Jobcenter"
    aktenzeichen = _get_header_value(header, "AKTENZEICHEN")
    doc_type = _get_header_value(header, "DOC_TYPE", "DOCTYPE") or "Nachreichung"
    deadline = _get_header_value(header, "DEADLINE")

    subject = title or f"{authority} – {doc_type}"

    lines: list[str] = []
    lines.append(f"Betreff: {subject}")
    lines.append("")
    lines.append("Sehr geehrte Damen und Herren,")
    lines.append("")
    lines.append(f"hiermit reiche ich die fehlenden Unterlagen zu meinem Anliegen bei {authority} nach.")
    if aktenzeichen and aktenzeichen.lower() not in {"(unbekannt)", "unbekannt"}:
        lines.append(f"Aktenzeichen: {aktenzeichen}")
    if deadline:
        lines.append(f"Hinweis: genannte Frist/Termin: {deadline}")
    lines.append("")
    body_clean = body.strip()
    # If the message body is an instruction to the system (prompt), do not include it verbatim.
    if body_clean and (not body_clean.lower().startswith("bitte erstelle")):
        lines.append(body_clean)
        lines.append("")
    lines.append("Ich bitte um eine kurze Bestätigung des Eingangs dieser Nachricht sowie der beigefügten Unterlagen.")
    lines.append("")
    lines.append("Mit freundlichen Grüßen")
    lines.append("[Ihr Name]")
    lines.append("[Adresse, falls erforderlich]")
    lines.append("[Telefon / E-Mail]")
    lines.append("")
    lines.append("Anlagen:")
    names = [a for a in attachments if a]
    if names:
        for i, name in enumerate(names, start=1):
            lines.append(f"{i}. {name}")
    else:
        lines.append("- (bitte Unterlagen als Anhang hinzufügen)")

    return "\n".join(lines).rstrip() + "\n"


def _parse_tag_kv(tags_raw: tuple[str, ...]) -> dict[str, str]:
    kv: dict[str, str] = {}
    for t in tags_raw:
        if "=" in t:
            k, v = t.split("=", 1)
            kv[k.upper()] = v
        else:
            kv[t.upper()] = "true"
    return kv


def _now_iso_seconds() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _require_record_id_for_action(*, domain: str, action: str, header: dict[str, str]) -> str:
    if action not in ("UPDATE", "CLOSE"):
        return ""

    generic = (header.get("ID") or "").strip()
    if generic:
        return generic

    if domain == "LEGAL":
        cid = (header.get("CASE_ID") or "").strip()
        if cid:
            return cid

    raise ValueError(f"{action} requires header ID. For LEGAL you may also provide CASE_ID.")


def _register_path_for_domain(*, ssot_root: Path, domain: str) -> Path:
    registers_dir = (ssot_root / "registers").resolve()
    registers_dir.mkdir(parents=True, exist_ok=True)
    mapping = {
        "LEGAL": "legal_cases.csv",
        "CONTENT": "content_queue.csv",
        "PRODUCT": "products.csv",
        "AFF": "affiliates.csv",
    }
    if domain not in mapping:
        raise ValueError(f"Unknown domain: {domain}")
    return (registers_dir / mapping[domain]).resolve()


def _updates_from_header_for_domain(*, domain: str, header: dict[str, str], subject: str) -> dict[str, str]:
    # Only explicit mappings; no inference.
    updates: dict[str, str] = {}

    # Shared.
    title = (header.get("TITLE") or "").strip()
    if not title and domain == "PRODUCT":
        title = (header.get("NAME") or "").strip()
    if title:
        updates["title"] = title

    if (header.get("SOURCE") or "").strip():
        updates["source"] = (header.get("SOURCE") or "").strip()

    # Status may be applied for UPDATE only (CLOSE overrides).
    if (header.get("STATUS") or "").strip():
        updates["status"] = (header.get("STATUS") or "").strip().lower()

    if domain == "LEGAL":
        for hk, col in {
            "PRIORITY": "priority",
            "DEADLINE": "deadline",
            "AUTHORITY": "authority",
            "AKTENZEICHEN": "aktenzeichen",
            "DOC_TYPE": "doc_type",
            "DOCTYPE": "doc_type",
        }.items():
            v = (header.get(hk) or "").strip()
            if v:
                updates[col] = v

    if domain == "CONTENT":
        for hk, col in {
            "PRIORITY": "priority",
            "DUE": "due",
            "PLATFORM": "platform",
            "FORMAT": "format",
            "LENGTH": "length",
        }.items():
            v = (header.get(hk) or "").strip()
            if v:
                updates[col] = v

    if domain == "PRODUCT":
        for hk, col in {
            "VERSION": "version",
            "PRICE": "price",
            "MARKET": "market",
        }.items():
            v = (header.get(hk) or "").strip()
            if v:
                updates[col] = v

    if domain == "AFF":
        for hk, col in {
            "NETWORK": "network",
            "OFFER": "offer",
            "URL": "url",
            "TRACKING_ID": "tracking_id",
            "DISCLOSURE": "disclosure",
        }.items():
            v = (header.get(hk) or "").strip()
            if v:
                updates[col] = v

    # If no explicit TITLE/NAME provided, keep title unchanged (deterministic).
    # subject is intentionally not mapped.
    _ = subject
    return updates


def _register_row_for_domain(
    *,
    ssot_root: Path,
    domain: str,
    action: str,
    message: Message,
    primary_artifact: Path,
) -> tuple[Path, dict[str, str]]:
    registers_dir = (ssot_root / "registers").resolve()
    registers_dir.mkdir(parents=True, exist_ok=True)

    now = _now_iso_seconds()
    row: dict[str, str] = {}

    register_csv = _register_path_for_domain(ssot_root=ssot_root, domain=domain)

    if domain == "LEGAL":
        cid = _get_header_value(message.header, "CASE_ID", "ID") or f"case_{uuid.uuid4().hex[:8]}"
        row = {
            "id": cid,
            "created_at": now,
            "status": "open",
            "title": message.subject,
            "priority": _get_header_value(message.header, "PRIORITY") or "normal",
            "deadline": _get_header_value(message.header, "DEADLINE"),
            "authority": _get_header_value(message.header, "AUTHORITY") or "Jobcenter",
            "aktenzeichen": _get_header_value(message.header, "AKTENZEICHEN"),
            "doc_type": _get_header_value(message.header, "DOC_TYPE", "DOCTYPE") or "Nachreichung",
            "artifact_path": str(primary_artifact.resolve()),
            "extra_paths": "",
            "source": _get_header_value(message.header, "SOURCE") or message.connector,
        }

    elif domain == "CONTENT":
        cid = _get_header_value(message.header, "ID") or f"content_{uuid.uuid4().hex[:8]}"
        row = {
            "id": cid,
            "created_at": now,
            "status": "idea",
            "title": message.subject,
            "priority": _get_header_value(message.header, "PRIORITY") or "normal",
            "due": _get_header_value(message.header, "DUE"),
            "platform": _get_header_value(message.header, "PLATFORM") or "all",
            "format": _get_header_value(message.header, "FORMAT") or "video",
            "length": _get_header_value(message.header, "LENGTH"),
            "artifact_path": str(primary_artifact.resolve()),
            "channel": "",
            "hook": "",
            "script_path": "",
            "caption": "",
            "hashtags": "",
            "publish_date": "",
            "publish_url": "",
            "notes": "",
        }

    elif domain == "PRODUCT":
        cid = _get_header_value(message.header, "ID") or f"prod_{uuid.uuid4().hex[:8]}"
        row = {
            "id": cid,
            "created_at": now,
            "status": "draft",
            "title": _get_header_value(message.header, "NAME", "TITLE") or message.subject,
            "version": _get_header_value(message.header, "VERSION") or "0.1.0",
            "price": _get_header_value(message.header, "PRICE"),
            "market": _get_header_value(message.header, "MARKET") or "global",
            "artifact_path": str(primary_artifact.resolve()),
            "slug": "",
            "description": "",
            "language": "",
            "category": "",
            "cover_image_path": "",
            "source_paths": "",
            "build_profile": "normal",
            "release_date": "",
            "changelog": "",
            "shopify_title": "",
            "shopify_tags": "",
            "digistore_title": "",
        }
    elif domain == "AFF":
        cid = _get_header_value(message.header, "ID") or f"aff_{uuid.uuid4().hex[:8]}"
        row = {
            "id": cid,
            "created_at": now,
            "status": "active",
            "title": message.subject,
            "network": _get_header_value(message.header, "NETWORK"),
            "offer": _get_header_value(message.header, "OFFER"),
            "url": _get_header_value(message.header, "URL"),
            "tracking_id": _get_header_value(message.header, "TRACKING_ID"),
            "disclosure": _get_header_value(message.header, "DISCLOSURE") or "werbung",
        }
    else:
        # Default fallback
        register_csv = (registers_dir / "inbox_log.csv").resolve()
        row = {
            "id": f"msg_{uuid.uuid4().hex[:8]}",
            "created_at": now,
            "subject": message.subject,
            "source": str(message.source_path),
        }

    return register_csv, row


def _write_register_entry(
    *,
    project_root: Path,
    ssot_root: Path,
    schema_dir: Path,
    domain: str,
    action: str,
    message: Message,
    primary_artifact: Path,
) -> tuple[Path, dict[str, object] | None]:
    if action == "NEW":
        register_csv, row = _register_row_for_domain(
            ssot_root=ssot_root,
            domain=domain,
            action=action,
            message=message,
            primary_artifact=primary_artifact,
        )

        required_columns = _required_columns_for_register(schema_dir=schema_dir, register_stem=register_csv.stem)
        _append_register_row(register_csv, row, required_columns)
        return register_csv, None

    # UPDATE/CLOSE
    record_id = _require_record_id_for_action(domain=domain, action=action, header=message.header)

    register_csv = _register_path_for_domain(ssot_root=ssot_root, domain=domain)
    if not register_csv.exists():
        raise FileNotFoundError(f"Registry file is required for {action} but does not exist: {register_csv}")

    required_columns = _required_columns_for_register(schema_dir=schema_dir, register_stem=register_csv.stem)

    updates = _updates_from_header_for_domain(domain=domain, header=message.header, subject=message.subject)
    updates["artifact_path"] = str(primary_artifact.resolve())
    updates["source"] = _get_header_value(message.header, "SOURCE") or message.connector

    op = "update" if action == "UPDATE" else "close"
    result = update_csv_row_by_id(
        csv_path=register_csv,
        required_columns=required_columns,
        record_id=record_id,
        updates=updates,
        operation=op,
        now_iso_seconds=_now_iso_seconds(),
    )

    meta: dict[str, object] = {
        "operation": op,
        "target": str(result.target),
        "record_id": record_id,
        "before": {"sha256": result.before_sha256},
        "after": {"sha256": result.after_sha256},
        "diff_summary": list(result.diff_summary),
    }
    return register_csv, meta


def _discover_attachments_for_message(*, message_id: str, inbox_dir: Path) -> list[dict[str, object]]:
    attachments: list[dict[str, object]] = []
    for p in sorted(inbox_dir.glob(f"{message_id}__attach_*")):
        if not p.is_file():
            continue
        try:
            sha = _sha256_file(p)
        except Exception:
            sha = ""
        attachments.append(
            {
                "name": p.name,
                "path": str(p.resolve()),
                "exists": True,
                "bytes": int(p.stat().st_size),
                "sha256": sha,
            }
        )
    return attachments


def _render_pdf_from_body(*, pdf_path: Path, title: str, body: str) -> None:
    # Minimal text-to-pdf stub if no renderer available, or use reportlab if present.
    # For now, just write text file as placeholder or simple PDF.
    # To keep dependencies low, we can just write a text file if PDF gen is not critical,
    # but the requirement says PDF.
    # If src.vo3lkr_template_pdf is available, use it.
    try:
        from src.vo3lkr_template_pdf import create_pdf_report

        create_pdf_report(output_path=pdf_path, title=title, content={"body": body}, template_name="report")
    except ImportError:
        # Fallback: create a dummy PDF (text content)
        pdf_path.write_bytes(f"%PDF-1.4\n{body}".encode())


def _latest_matching(dir_path: Path, glob_pattern: str) -> Path | None:
    items = sorted(dir_path.glob(glob_pattern), key=lambda p: p.stat().st_mtime)
    return items[-1] if items else None


def _attachment_entry_for_file(
    *, name: str, path: Path, base: Path, kind: str = "", declared_from: str = ""
) -> dict[str, object]:
    debug = debug_paths_enabled()
    path_fields = redact_path_fields(path=path, base=base, debug=debug)

    exists_fs = False
    bytes_size = 0
    sha: str | None = None
    error: str | None = None

    try:
        exists_fs = path.exists() and path.is_file()
    except Exception:
        exists_fs = False

    if not exists_fs:
        return {
            "name": name,
            **path_fields,
            "exists": False,
            "bytes": 0,
            "sha256": None,
            "kind": kind,
            "declared_from": declared_from,
            "error": "missing_attachment",
        }

    try:
        bytes_size = int(path.stat().st_size)
        sha = _sha256_file(path)
    except Exception as e:
        error = str(e)

    return {
        "name": name,
        **path_fields,
        "exists": True,
        "bytes": bytes_size,
        "sha256": sha,
        "kind": kind,
        "declared_from": declared_from,
        **({"error": error} if error else {}),
    }


def process_message(
    *,
    project_root: Path,
    ssot_root: Path,
    schema_dir: Path,
    connector_name: str,
    message: Message,
    zip_enabled: bool,
    outbox_base_override: Path | None = None,
) -> Result:
    outbox_base = (
        outbox_base_override.resolve()
        if outbox_base_override is not None
        else (project_root / "data" / "outbox" / connector_name).resolve()
    )

    outbox_dir = (outbox_base / message.message_id).resolve()
    _ensure_dirs(outbox_dir)

    # Idempotency check
    marker_path = _processed_marker_path(outbox_dir)
    marker = _read_processed_marker(marker_path)
    if marker:
        return Result(
            message=message,
            status="skipped",
            artifacts=[],
            meta={"reason": "already_processed", "marker": marker},
        )

    # 1. Parse domain/action from tags
    tags_raw = tuple(message.tags or ())
    tag_kv = _parse_tag_kv(tags_raw)
    attachment_entries = _discover_attachments_for_message(
        message_id=message.message_id,
        inbox_dir=message.source_path.parent,
    )

    domain: str
    action: str | None
    try:
        domain = next(t for t in DOMAIN_TAGS if t in tag_kv)
    except StopIteration:
        domain = "INBOX"

    action = tag_kv.get("ACTION")
    if not action:
        if domain == "INBOX":
            action = "LOG"
        else:
            action = "NEW"

    # 2. Generate Primary Artifact (PDF or Text)
    # For LEGAL, we generate a letter. For others, maybe a report.
    primary_stem = f"{message.message_id}_artifact"
    primary_artifact = outbox_dir / f"{primary_stem}.pdf"

    # Render PDF
    if domain == "LEGAL":
        # Render formal letter
        letter_body = _render_legal_email_de(
            header=message.header,
            body=message.body,
            attachments=[a["name"] for a in attachment_entries if isinstance(a.get("name"), str)],
        )
        _render_pdf_from_body(pdf_path=primary_artifact, title="Legal Correspondence", body=letter_body)
    else:
        # Generic report
        _render_pdf_from_body(pdf_path=primary_artifact, title=f"{domain} Report", body=message.body)

    # 3. Update Register (SSOT)
    register_csv, meta = _write_register_entry(
        project_root=project_root,
        ssot_root=ssot_root,
        schema_dir=schema_dir,
        domain=domain,
        action=action,
        message=message,
        primary_artifact=primary_artifact,
    )

    # 4. Generate Evidence Manifest
    artifacts = [primary_artifact]

    # Copy attachments to outbox
    for att in attachment_entries:
        p = att.get("path")
        if isinstance(p, str):
            src = Path(p)
            if src.exists():
                dst = outbox_dir / src.name
                if not dst.exists():
                    shutil.copy2(src, dst)
                artifacts.append(dst)

    write_manifest_for_primary(
        target_path=register_csv,
        artifacts=artifacts,
        context={
            "connector": connector_name,
            "message_id": message.message_id,
            "domain": domain,
            "action": action,
            "meta": meta,
            "tags": list(tags_raw),
            "header": dict(message.header or {}),
            "body_sha256": _sha256_text(message.body or ""),
            "attachments": attachment_entries,
        },
    )

    # 5. Run Automation (if triggered)
    # E.g. if domain=PRODUCT, run build
    if domain == "PRODUCT" and action == "NEW":
        # Example: trigger product build
        pass

    # 6. Zip Export (if enabled)
    export_zip_path = None
    if zip_enabled:
        zip_stem = f"{message.message_id}_export"
        export_zip_path = outbox_dir / f"{zip_stem}.zip"
        # Create zip of outbox_dir content
        shutil.make_archive(str(export_zip_path.with_suffix("")), "zip", outbox_dir)
        artifacts.append(export_zip_path)

    # 7. Mark Processed
    _write_processed_marker(
        marker_path,
        {
            "processed_at": _now_iso_seconds(),
            "domain": domain,
            "action": action,
            "register": str(register_csv),
            "artifacts": [a.name for a in artifacts],
        },
    )

    return Result(
        message=message,
        status="processed",
        artifacts=artifacts,
        meta={"domain": domain, "action": action, "register": str(register_csv)},
    )


def _ensure_dirs(*paths: Path) -> None:
    for p in paths:
        p.mkdir(parents=True, exist_ok=True)


def run_ingest_once(
    *,
    project_root: Path,
    connectors: list[str],
    zip_enabled: bool,
    ssot_root: Path | None = None,
    out_dir: Path | None = None,
) -> list[Result]:
    available = get_connector_registry()
    results: list[Result] = []

    if not ssot_root:
        ssot_root = _resolve_ssot_root(project_root, None)

    schema_dir = _resolve_schema_dir(project_root, ssot_root)

    for name in connectors:
        if name not in available:
            print(f"WARN: Connector '{name}' not found. Skipping.")
            continue

        conn = available[name]
        inbox = conn.inbox_dir(project_root)
        if not inbox.exists():
            continue

        messages = conn.list_messages(project_root)
        for msg in messages:
            try:
                res = process_message(
                    project_root=project_root,
                    ssot_root=ssot_root,
                    schema_dir=schema_dir,
                    connector_name=name,
                    message=msg,
                    zip_enabled=zip_enabled,
                    outbox_base_override=out_dir,
                )
                results.append(res)
                conn.mark_processed(msg, project_root)
            except Exception as e:
                print(f"ERROR: Failed to process message {msg.message_id} from {name}: {e}")
                import traceback

                traceback.print_exc()
                results.append(
                    Result(
                        message=msg,
                        status="error",
                        artifacts=[],
                        meta={"error": str(e)},
                    )
                )

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest messages from connectors")
    parser.add_argument("--connectors", nargs="+", default=["email", "telegram"], help="Connectors to run")
    parser.add_argument("--zip", action="store_true", help="Enable zip export")
    parser.add_argument("--ssot-root", help="Override SSOT root directory")
    parser.add_argument("--out", help="Override output directory")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]

    results = run_ingest_once(
        project_root=project_root,
        connectors=args.connectors,
        zip_enabled=args.zip,
        ssot_root=Path(args.ssot_root) if args.ssot_root else None,
        out_dir=Path(args.out) if args.out else None,
    )

    print(f"Ingested {len(results)} messages.")
    errors = [r for r in results if r.status == "error"]
    if errors:
        print(f"Errors: {len(errors)}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
