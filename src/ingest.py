from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import os
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Iterable

from src.automation import run_automation
from src.config import load_connector_config
from src.evidence import sha256_file, write_manifest_for_primary
from src.paths import debug_paths_enabled, redact_path_fields

from src.connectors.base import Message, Result, now_iso, safe_message_id_from_path
from src.connectors import get_connector_registry
from src.connectors.tagging_v1 import parse_tagging_spec_v1
from src.ssot_csv import update_csv_row_by_id


DOMAIN_TAGS = ("LEGAL", "CONTENT", "PRODUCT", "AFF", "OPS", "FIN")
ACTION_TAGS = ("NEW", "UPDATE", "CLOSE")


def _get_logger() -> logging.Logger:
    logger = logging.getLogger(__name__)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    logger.propagate = False
    formatter = logging.Formatter("%(message)s")
    handler_out = logging.StreamHandler(sys.stdout)
    handler_out.setLevel(logging.INFO)
    handler_out.addFilter(lambda record: record.levelno < logging.ERROR)
    handler_out.setFormatter(formatter)
    handler_err = logging.StreamHandler(sys.stderr)
    handler_err.setLevel(logging.ERROR)
    handler_err.setFormatter(formatter)
    logger.addHandler(handler_out)
    logger.addHandler(handler_err)
    return logger


logger = _get_logger()


def _redacted_path_value(*, path: Path, base: Path) -> str:
    """Return a privacy-safe path string by default.

    Uses repo-relative paths when possible; falls back to filename when not.
    If debug paths are enabled, returns an absolute path.
    """

    debug = debug_paths_enabled()
    fields = redact_path_fields(path=path, base=base, debug=debug)
    return str(fields.get("path_abs") or fields.get("path_rel") or path.name)


def _redacted_path_fields_for_response(*, key: str, path: Path, base: Path) -> dict[str, str]:
    """Return response.json-friendly path fields.

    - <key>: relative path by default
    - <key>_abs: absolute path only when debug enabled
    """

    debug = debug_paths_enabled()
    fields = redact_path_fields(path=path, base=base, debug=debug)
    out: dict[str, str] = {key: str(fields.get("path_rel") or path.name)}
    if fields.get("path_abs"):
        out[f"{key}_abs"] = str(fields["path_abs"])
    return out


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
        raise ValueError(
            f"Register header mismatch for {register_csv}. Expected {expected} but found {header}."
        )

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

    raise ValueError(
        f"{action} requires header ID. For LEGAL you may also provide CASE_ID."
    )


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
    project_root: Path,
    ssot_root: Path,
    domain: str,
    action: str,
    message: Message,
    primary_artifact: Path,
) -> tuple[Path, dict[str, str]]:
    registers_dir = (ssot_root / "registers").resolve()
    registers_dir.mkdir(parents=True, exist_ok=True)

    now = _now_iso_seconds()

    status_map = {"NEW": "new", "UPDATE": "update", "CLOSE": "closed"}
    status = (message.header.get("STATUS") or "").strip() or status_map.get(action, "new")

    source = _get_header_value(message.header, "SOURCE") or _redacted_path_value(path=message.source_path, base=project_root)
    artifact_path = _redacted_path_value(path=primary_artifact, base=project_root)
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
        platform = _get_header_value(message.header, "PLATFORM", "CHANNEL") or message.connector or "unknown"
        fmt = _get_header_value(message.header, "FORMAT") or "text"
        length_val = (_get_header_value(message.header, "LENGTH") or "").strip()
        if not length_val:
            try:
                length_val = str(len(message.body or ""))
            except Exception:
                length_val = ""
        row = {
            "id": content_id,
            "created_at": now if action == "NEW" else "",
            "updated_at": now,
            "priority": _get_header_value(message.header, "PRIORITY"),
            "due": _get_header_value(message.header, "DUE"),
            "platform": platform,
            "format": fmt,
            "length": length_val,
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
    ssot_root: Path,
    schema_dir: Path,
    domain: str,
    action: str,
    message: Message,
    primary_artifact: Path,
) -> tuple[Path, dict[str, object] | None]:
    if action == "NEW":
        register_csv, row = _register_row_for_domain(
            project_root=project_root,
            ssot_root=ssot_root,
            domain=domain,
            action=action,
            message=message,
            primary_artifact=primary_artifact,
        )

        before_sha = sha256_file(register_csv) if register_csv.exists() else ""

        required_columns = _required_columns_for_register(schema_dir=schema_dir, register_stem=register_csv.stem)
        _append_register_row(register_csv, row, required_columns)

        after_sha = sha256_file(register_csv) if register_csv.exists() else ""
        record_id = str(row.get("id") or "")
        debug = debug_paths_enabled()
        target_fields = redact_path_fields(path=register_csv, base=ssot_root, debug=debug)
        meta: dict[str, object] = {
            "operation": "append",
            "target": str(target_fields.get("path_rel") or register_csv.name),
            **({"target_abs": str(target_fields.get("path_abs"))} if target_fields.get("path_abs") else {}),
            "record_id": record_id,
            "before": {"sha256": before_sha},
            "after": {"sha256": after_sha},
            "diff_summary": ["append_row"],
        }
        return register_csv, meta

    # UPDATE/CLOSE
    record_id = _require_record_id_for_action(domain=domain, action=action, header=message.header)

    register_csv = _register_path_for_domain(ssot_root=ssot_root, domain=domain)
    if not register_csv.exists():
        raise FileNotFoundError(
            f"Registry file is required for {action} but does not exist: {register_csv}"
        )

    required_columns = _required_columns_for_register(schema_dir=schema_dir, register_stem=register_csv.stem)

    updates = _updates_from_header_for_domain(domain=domain, header=message.header, subject=message.subject)
    updates["artifact_path"] = _redacted_path_value(path=primary_artifact, base=project_root)
    updates["source"] = _get_header_value(message.header, "SOURCE") or _redacted_path_value(path=message.source_path, base=project_root)

    op = "update" if action == "UPDATE" else "close"
    result = update_csv_row_by_id(
        csv_path=register_csv,
        required_columns=required_columns,
        record_id=record_id,
        updates=updates,
        operation=op,
        now_iso_seconds=_now_iso_seconds(),
    )

    debug = debug_paths_enabled()
    target_fields = redact_path_fields(path=register_csv, base=ssot_root, debug=debug)
    meta: dict[str, object] = {
        "operation": op,
        "target": str(target_fields.get("path_rel") or register_csv.name),
        **({"target_abs": str(target_fields.get("path_abs"))} if target_fields.get("path_abs") else {}),
        "record_id": record_id,
        "before": {"sha256": result.before_sha256},
        "after": {"sha256": result.after_sha256},
        "diff_summary": list(result.diff_summary),
    }
    return register_csv, meta


def _discover_attachments_for_message(*, message_id: str, inbox_dir: Path) -> list[dict[str, object]]:
    attachments: list[dict[str, object]] = []
    debug = debug_paths_enabled()
    for p in sorted(inbox_dir.glob(f"{message_id}__attach_*")):
        if not p.is_file():
            continue

        bytes_size = 0
        sha: str | None = None
        error: str | None = None
        exists = False
        try:
            bytes_size = int(p.stat().st_size)
            if bytes_size <= 0:
                error = "empty_attachment"
            else:
                sha = sha256_file(p)
                if not _is_hex_sha256(sha):
                    error = "invalid_sha256"
                else:
                    exists = True
        except OSError as e:
            error = str(e)

        # Contract: attachment path_rel should be relative to the connector inbox root.
        path_fields = redact_path_fields(path=p, base=inbox_dir, debug=debug)
        attachments.append(
            {
                "name": p.name,
                **path_fields,
                "exists": bool(exists),
                "bytes": int(bytes_size),
                "sha256": sha,
                **({"error": error} if error else {}),
            }
        )
    return attachments


def _attachment_entry_for_file(*, name: str, path: Path, base: Path, kind: str = "", declared_from: str = "") -> dict[str, object]:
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
        if bytes_size <= 0:
            error = "empty_attachment"
        else:
            sha = sha256_file(path)
            if not _is_hex_sha256(sha):
                error = "invalid_sha256"
    except OSError as e:
        error = str(e)

    return {
        "name": name,
        **path_fields,
        "exists": bool((error is None) and exists_fs and bytes_size > 0 and _is_hex_sha256(sha)),
        "bytes": int(bytes_size),
        "sha256": sha,
        "kind": kind,
        "declared_from": declared_from,
        **({"error": error} if error else {}),
    }


def _sanitize_filename(name: str) -> str:
    out: list[str] = []
    for ch in (name or ""):
        if ch.isalnum() or ch in (" ", "-", "_", "."):
            out.append(ch)
        else:
            out.append("_")
    s = "".join(out).strip(" ._")
    return (s[:120] or "attachment.bin")


def _extract_eml_attachments_to_outbox(*, eml_path: Path, outbox_dir: Path) -> list[dict[str, object]]:
    from email import policy
    from email.errors import MessageError
    from email.parser import BytesParser

    try:
        raw_bytes = eml_path.read_bytes()
    except OSError as e:
        return [
            {
                "name": eml_path.name,
                **redact_path_fields(path=eml_path, base=eml_path.parent, debug=debug_paths_enabled()),
                "exists": False,
                "bytes": 0,
                "sha256": None,
                "kind": "eml",
                "declared_from": "eml_parse",
                "error": f"read_failed: {e}",
            }
        ]

    try:
        msg = BytesParser(policy=policy.default).parsebytes(raw_bytes)
    except (MessageError, ValueError) as e:
        return [
            {
                "name": eml_path.name,
                **redact_path_fields(path=eml_path, base=eml_path.parent, debug=debug_paths_enabled()),
                "exists": False,
                "bytes": 0,
                "sha256": None,
                "kind": "eml",
                "declared_from": "eml_parse",
                "error": f"parse_failed: {e}",
            }
        ]

    attachments_dir = (outbox_dir / "attachments").resolve()
    attachments_dir.mkdir(parents=True, exist_ok=True)

    entries: list[dict[str, object]] = []
    idx = 0
    for part in msg.walk():
        if part.get_content_maintype() == "multipart":
            continue

        filename = part.get_filename() or ""
        disp = (part.get_content_disposition() or "").lower()
        if not filename and disp != "attachment":
            continue

        idx += 1
        base_name = _sanitize_filename(filename) if filename else f"attachment_{idx:02d}.bin"

        data: bytes | None
        try:
            data = part.get_payload(decode=True)
        except Exception:
            data = None

        if data is None:
            try:
                content = part.get_content()
                if isinstance(content, str):
                    data = content.encode("utf-8")
                elif isinstance(content, bytes):
                    data = content
            except Exception:
                data = None

        dest = (attachments_dir / base_name).resolve()
        if dest.exists():
            # deterministic de-dup
            stem = dest.stem
            suffix = dest.suffix
            n = 2
            while True:
                cand = (attachments_dir / f"{stem}__{n}{suffix}").resolve()
                if not cand.exists():
                    dest = cand
                    break
                n += 1

        if not data:
            entries.append(
                {
                    "name": dest.name,
                    **redact_path_fields(path=dest, base=outbox_dir, debug=debug_paths_enabled()),
                    "exists": False,
                    "bytes": 0,
                    "sha256": None,
                    "kind": "eml",
                    "declared_from": "eml_parse",
                    "error": "empty_attachment",
                }
            )
            continue

        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)

        entries.append(
            _attachment_entry_for_file(
                name=dest.name,
                path=dest,
                base=outbox_dir,
                kind="eml",
                declared_from="eml_parse",
            )
        )

    return entries


def _attachment_entries_for_message(*, project_root: Path, connector_name: str, message: Message, outbox_dir: Path) -> list[dict[str, object]]:
    inbox_dir = message.source_path.parent

    entries: list[dict[str, object]] = []
    seen_keys: set[tuple[str, str]] = set()

    if connector_name == "eml" and message.source_path.suffix.lower() == ".eml":
        for e in _extract_eml_attachments_to_outbox(eml_path=message.source_path, outbox_dir=outbox_dir):
            k = (str(e.get("path_rel") or ""), str(e.get("name") or ""))
            if k in seen_keys:
                continue
            seen_keys.add(k)
            entries.append(e)

    for a in (message.attachments or ()):
        base = inbox_dir
        try:
            if outbox_dir.resolve() in a.path.resolve().parents:
                base = outbox_dir
            elif inbox_dir.resolve() in a.path.resolve().parents:
                base = inbox_dir
            else:
                base = project_root
        except Exception:
            base = project_root

        e = _attachment_entry_for_file(
            name=a.name,
            path=a.path,
            base=base,
            kind=getattr(a, "kind", "") or "",
            declared_from=getattr(a, "declared_from", "") or "",
        )
        k = (str(e.get("path_rel") or ""), str(e.get("name") or ""))
        if k in seen_keys:
            continue
        seen_keys.add(k)
        entries.append(e)

    # Back-compat: Tagging v1 attachment convention alongside inbox message
    if not entries:
        for e in _discover_attachments_for_message(message_id=message.message_id, inbox_dir=inbox_dir):
            k = (str(e.get("path_rel") or ""), str(e.get("name") or ""))
            if k in seen_keys:
                continue
            seen_keys.add(k)
            entries.append(e)

    return entries


def _render_pdf_from_body(*, pdf_path: Path, title: str, body: str) -> None:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas
    except ImportError as e:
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


def _list_messages_from_inbox_dir(*, connector_name: str, inbox_dir: Path) -> list[Message]:
    if not inbox_dir.exists():
        return []

    messages: list[Message] = []
    for path in sorted(inbox_dir.glob("*.txt")):
        if path.name.startswith("_"):
            continue
        # Tagging v1 attachment files live alongside the message ("<msg_stem>__attach_*")
        # and should never be treated as independent messages.
        if "__attach_" in path.stem.lower():
            continue

        try:
            raw = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raw = ""

        if raw:
            parsed = parse_tagging_spec_v1(text=raw, source_path=path)
            sender = parsed.header.get("FROM", connector_name)
            subject = parsed.header.get("SUBJECT") or parsed.header.get("TITLE") or "(no subject)"
            body = parsed.body
            tags = parsed.tags_raw
            header = parsed.header
            attachments = parsed.attachments
        else:
            sender = connector_name
            subject = "(invalid utf-8)"
            body = ""
            tags = ()
            header = {}
            attachments = ()

        messages.append(
            Message(
                connector=connector_name,
                message_id=safe_message_id_from_path(path),
                received_at_iso=now_iso(),
                sender=sender,
                subject=subject,
                body=body,
                tags=tuple(tags),
                header=dict(header),
                source_path=path,
                attachments=tuple(attachments),
            )
        )

    return messages


def _mark_processed_in_inbox_dir(*, inbox_dir: Path, message: Message) -> None:
    processed = (inbox_dir / "_processed").resolve()
    processed.mkdir(parents=True, exist_ok=True)

    src = message.source_path
    if not src.exists():
        return

    dest = processed / src.name
    if dest.exists():
        dest = processed / f"{src.stem}__processed{src.suffix}"

    src.replace(dest)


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
    inbox_path = message.source_path
    outbox_base = (
        outbox_base_override.resolve()
        if outbox_base_override is not None
        else (project_root / "data" / "outbox" / connector_name).resolve()
    )

    outbox_dir = (outbox_base / message.message_id).resolve()
    _ensure_dirs(outbox_dir)

    processed_at = now_iso()

    tags_raw = tuple(message.tags or ())
    tag_kv = _parse_tag_kv(tags_raw)
    attachment_entries = _attachment_entries_for_message(
        project_root=project_root,
        connector_name=connector_name,
        message=message,
        outbox_dir=outbox_dir,
    )
    domain: str
    action: str | None
    try:
        domain = _domain_from_tags(tags_raw)
        action = _action_from_tags(tags_raw)
    except ValueError as e:
        response_path = outbox_dir / "response.json"
        response = {
            "schema_version": "1.0",
            "connector": connector_name,
            "message_id": message.message_id,
            "received_at": message.received_at_iso,
            "processed_at": processed_at,
            "status": "fail",
            "error": str(e),
            "tags": list(tags_raw),
            "header": dict(message.header or {}),
        }
        response.update(_redacted_path_fields_for_response(key="source", path=inbox_path, base=project_root))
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
                "attachments": attachment_entries,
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
            "status": "skipped",
            "error": "invalid_utf8",
        }
        response.update(_redacted_path_fields_for_response(key="source", path=inbox_path, base=project_root))
        response.update(_redacted_path_fields_for_response(key="work_dir", path=work_dir, base=project_root))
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

        # Domain specialization: LEGAL + OUT:REPORT -> deterministic email draft (DE)
        legal_email: Path | None = None
        if domain == "LEGAL" and (out_mode == "REPORT"):
            legal_email = work_dir / "anschreiben_email.txt"
            email_text = _render_legal_email_de(
                header=dict(message.header or {}),
                body=message.body or "",
                attachments=[str(a.get("name")) for a in attachment_entries if a.get("name")],
            )
            _write_text(legal_email, email_text)
            artifacts.append(legal_email)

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
        if domain == "LEGAL" and out_mode == "REPORT" and legal_email and legal_email.exists():
            primary_artifact = legal_email
        elif out_mode == "PDF" and pdf_path and pdf_path.exists():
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

        # Register writes (#NEW/#UPDATE/#CLOSE). Default to NEW for content to ensure SSOT coverage.
        if domain == "CONTENT" and not action:
            action = "NEW"

        ssot_meta: dict[str, object] | None = None
        if action:
            reg_path, ssot_meta = _write_register_entry(
                project_root=project_root,
                ssot_root=ssot_root,
                schema_dir=schema_dir,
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
            "tagging_spec": "v1.0",
            "tags": list(tags_raw),
            "header": dict(message.header or {}),
            "domain": domain,
            "action": action,
            "out": out_mode or None,
            "status": "ok",
            "primary_artifact": (primary_artifact.name if primary_artifact else None),
            "artifacts": [p.name for p in artifacts if p.exists()],
        }
        response.update(_redacted_path_fields_for_response(key="source", path=inbox_path, base=project_root))
        response.update(_redacted_path_fields_for_response(key="work_dir", path=work_dir, base=project_root))
        response.update(_redacted_path_fields_for_response(key="ssot_root", path=ssot_root, base=project_root))
        if primary_artifact is not None:
            response.update(_redacted_path_fields_for_response(key="primary_artifact", path=primary_artifact, base=project_root))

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
        context: dict[str, object] = {
            "pipeline": "ingest",
            "connector": connector_name,
            "message_id": message.message_id,
            "tagging_spec": "v1.0",
            "tags": list(tags_raw),
            "header": dict(message.header or {}),
            "body_sha256": _sha256_text(message.body or ""),
            "attachments": attachment_entries,
        }
        if ssot_meta is not None:
            context["ssot"] = ssot_meta

        manifest_path, manifest_sha_path = write_manifest_for_primary(
            primary_path=response_path,
            artifacts=[response_path, *copied],
            context=context,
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

    except Exception:
        status = "fail"
        err = sys.exc_info()[1]
        error = str(err)

        response_path = outbox_dir / "response.json"
        response = {
            "schema_version": "1.0",
            "connector": connector_name,
            "message_id": message.message_id,
            "received_at": message.received_at_iso,
            "processed_at": processed_at,
            "status": status,
            "error": error,
        }
        response.update(_redacted_path_fields_for_response(key="source", path=inbox_path, base=project_root))
        response.update(_redacted_path_fields_for_response(key="work_dir", path=work_dir, base=project_root))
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
    inbox_dir_override: Path | None = None,
    outbox_dir_override: Path | None = None,
    inbox_dir_overrides: dict[str, Path] | None = None,
    outbox_dir_overrides: dict[str, Path] | None = None,
    ssot_root: Path | None = None,
    reprocess: bool = False,
    only: str | None = None,
    limit: int | None = None,
) -> list[Result]:
    root = project_root.resolve() if project_root else _project_root()

    resolved_ssot_root = _resolve_ssot_root(root, str(ssot_root) if ssot_root is not None else None)
    schema_dir = _resolve_schema_dir(root, resolved_ssot_root)

    available = get_connector_registry()

    connectors_list = list(connectors)

    if limit is not None:
        try:
            limit = int(limit)
        except Exception:
            raise ValueError("--limit must be an integer")
        if limit <= 0:
            raise ValueError("--limit must be > 0")

    results: list[Result] = []

    run_id = uuid.uuid4().hex
    processed_count = 0

    for name in connectors_list:
        if name not in available:
            raise ValueError(f"Unknown connector: {name}. Supported: {sorted(available.keys())}")

        connector = available[name]

        # Override precedence (simple + deterministic):
        # global CLI override > per-connector config override > connector default
        if inbox_dir_override is not None:
            inbox = inbox_dir_override.resolve()
        elif inbox_dir_overrides is not None and name in inbox_dir_overrides:
            inbox = inbox_dir_overrides[name].resolve()
        else:
            inbox = connector.inbox_dir(root)

        if outbox_dir_override is not None:
            outbox_base = outbox_dir_override.resolve()
        elif outbox_dir_overrides is not None and name in outbox_dir_overrides:
            outbox_base = outbox_dir_overrides[name].resolve()
        else:
            outbox_base = connector.outbox_dir(root)
        _ensure_dirs(inbox, outbox_base)

        messages = list(connector.list_messages(root, inbox_dir=inbox))

        if only:
            messages = [m for m in messages if m.message_id == only]

        for msg in messages:
            if limit is not None and processed_count >= limit:
                return results

            outbox_dir = (outbox_base / msg.message_id).resolve()
            marker_path = _processed_marker_path(outbox_dir)

            if (not reprocess) and marker_path.exists():
                marker = _read_processed_marker(marker_path) or {}
                artifacts = []
                try:
                    artifacts = [Path(p) for p in (marker.get("artifacts") or []) if isinstance(p, str)]
                except Exception:
                    artifacts = []

                results.append(
                    Result(
                        connector=name,
                        message_id=msg.message_id,
                        status="skipped",
                        processed_at_iso=now_iso(),
                        outbox_dir=outbox_dir,
                        artifacts=tuple(artifacts),
                        error="already_processed",
                    )
                )

                # Still move/mark the inbox file so reruns stay deterministic.
                connector.mark_processed(msg, root, inbox_dir=inbox)

                processed_count += 1
                continue

            res = process_message(
                project_root=root,
                ssot_root=resolved_ssot_root,
                schema_dir=schema_dir,
                connector_name=name,
                message=msg,
                zip_enabled=zip_enabled,
                outbox_base_override=outbox_base,
            )
            results.append(res)

            connector.mark_processed(msg, root, inbox_dir=inbox)

            # Write processed marker for ok/skipped outcomes.
            if res.status in {"ok", "skipped"}:
                marker_payload = {
                    "schema_version": "1.0",
                    "message_id": res.message_id,
                    "connector": res.connector,
                    "status": res.status,
                    "processed_at": res.processed_at_iso,
                    "run_id": run_id,
                    "artifacts": [str(p) for p in res.artifacts],
                }
                try:
                    _write_processed_marker(_processed_marker_path(res.outbox_dir), marker_payload)
                except Exception:
                    pass

            processed_count += 1

    return results


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ingest",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python -m src.ingest --connectors telegram\n"
            "  python -m src.ingest --source telegram --inbox ./data/inbox/telegram --outbox ./data/outbox/telegram\n"
        ),
    )
    p.add_argument(
        "--config",
        default=None,
        help=(
            "Connector config path. Default search path: 01_SYSTEM/base/CONNECTOR_CONFIG.json\n"
            "Merge order: CLI flags > CONNECTOR_CONFIG.json > template defaults."
        ),
    )
    p.add_argument(
        "--connectors",
        default=None,
        help="Comma-separated connectors. If omitted, uses config enabled_connectors.",
    )
    p.add_argument(
        "--source",
        default=None,
        help="Alias for --connectors (compatibility).",
    )
    p.add_argument(
        "--inbox",
        default=None,
        help=(
            "Optional inbox directory override (applies to selected connectors). "
            "CLI overrides take precedence over config defaults."
        ),
    )
    p.add_argument(
        "--outbox",
        default=None,
        help=(
            "Optional outbox directory override (applies to selected connectors). "
            "CLI overrides take precedence over config defaults."
        ),
    )
    zip_group = p.add_mutually_exclusive_group()
    zip_group.add_argument(
        "--zip",
        action="store_true",
        help="Force enable ZIP creation (overrides config).",
    )
    zip_group.add_argument(
        "--no-zip",
        action="store_true",
        help="Disable ZIP creation (overrides config).",
    )

    dbg_group = p.add_mutually_exclusive_group()
    dbg_group.add_argument(
        "--debug-paths",
        action="store_true",
        help="Include absolute paths in manifests (overrides config).",
    )
    dbg_group.add_argument(
        "--no-debug-paths",
        action="store_true",
        help="Exclude absolute paths in manifests (overrides config).",
    )
    proc_group = p.add_mutually_exclusive_group()
    proc_group.add_argument(
        "--reprocess",
        action="store_true",
        help="Re-run processing even if outbox/.processed.json exists (overrides config).",
    )
    proc_group.add_argument(
        "--skip-processed",
        action="store_true",
        help="Skip processing when outbox/.processed.json exists (overrides config).",
    )
    p.add_argument(
        "--only",
        default=None,
        help="Process only a single message id (exact match).",
    )
    p.add_argument(
        "--limit",
        default=None,
        help="Process at most N messages (across selected connectors).",
    )
    p.add_argument(
        "--ssot-root",
        default=None,
        help=(
            "SSOT root directory to write registers into (expects registers/ and optionally schemas/).\n"
            "Default selection: VO3LK3R_HOME/01_SYSTEM -> %USERPROFILE%/Vo3lk3r/01_SYSTEM (Windows) -> repo 01_SYSTEM"
        ),
    )
    return p


def main() -> None:
    args = build_parser().parse_args()

    if args.connectors is not None and args.source is not None:
        raise SystemExit("Provide only one of --connectors or --source")

    root = _project_root()

    # Load config (template defaults + optional local CONNECTOR_CONFIG.json + CLI overrides)
    cli_overrides: dict[str, object] = {}
    if args.ssot_root:
        cli_overrides.setdefault("paths", {})
        cli_overrides["paths"]["ssot_root"] = str(args.ssot_root)
    cfg = load_connector_config(
        config_path=(str(args.config) if args.config else None),
        cli_overrides=cli_overrides,
        repo_root=root,
    )

    connectors_raw = args.connectors if args.connectors is not None else args.source
    if connectors_raw is None:
        connectors = list(cfg.enabled_connectors)
    else:
        connectors = [c.strip() for c in str(connectors_raw).split(",") if c.strip()]

    # Determine effective defaults and apply CLI overrides.
    zip_enabled = bool(cfg.zip_enabled)
    if bool(args.zip):
        zip_enabled = True
    if bool(args.no_zip):
        zip_enabled = False

    debug_paths = bool(cfg.debug_paths)
    if bool(args.debug_paths):
        debug_paths = True
    if bool(args.no_debug_paths):
        debug_paths = False

    skip_processed = bool(cfg.skip_processed)
    if bool(args.reprocess):
        skip_processed = False
    if bool(args.skip_processed):
        skip_processed = True
    reprocess = not skip_processed

    if debug_paths:
        os.environ["VO3LK3R_DEBUG_PATHS"] = "1"
    else:
        os.environ.pop("VO3LK3R_DEBUG_PATHS", None)

    inbox_override = (root / args.inbox).resolve() if args.inbox else None
    outbox_override = (root / args.outbox).resolve() if args.outbox else None

    # Limit: CLI wins; otherwise config.
    limit: int | None
    if args.limit is not None:
        try:
            lim = int(args.limit)
        except Exception:
            raise SystemExit("--limit must be an integer")
        limit = None if lim <= 0 else lim
    else:
        limit = cfg.limit

    results = run_ingest_once(
        project_root=root,
        connectors=connectors,
        zip_enabled=zip_enabled,
        inbox_dir_override=inbox_override,
        outbox_dir_override=outbox_override,
        inbox_dir_overrides=dict(cfg.inbox_by_connector),
        outbox_dir_overrides=dict(cfg.outbox_by_connector),
        ssot_root=cfg.ssot_root,
        reprocess=reprocess,
        only=(str(args.only).strip() if args.only else None),
        limit=limit,
    )

    def _result_to_jsonable(r: Result) -> dict:
        outbox_fields = redact_path_fields(path=r.outbox_dir, base=root, debug=debug_paths_enabled())
        artifacts_rel: list[str] = []
        for p in r.artifacts:
            try:
                f = redact_path_fields(path=Path(p), base=root, debug=debug_paths_enabled())
                artifacts_rel.append(str(f.get("path_rel") or Path(p).name))
            except Exception:
                artifacts_rel.append(str(p))
        return {
            "connector": r.connector,
            "message_id": r.message_id,
            "status": r.status,
            "processed_at_iso": r.processed_at_iso,
            "outbox_dir": str(outbox_fields.get("path_rel") or r.outbox_dir.name),
            "artifacts": artifacts_rel,
            "error": r.error,
        }

    out = {
        "schema_version": "1.0",
        "generated_at": datetime.now().isoformat(),
        "results": [_result_to_jsonable(r) for r in results],
    }

    logger.info(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
