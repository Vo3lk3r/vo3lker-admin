from __future__ import annotations

# ruff: noqa: E402
import argparse
import contextlib
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date as date_type
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.errors import (
    ConfigError,
    ErrorContext,
    FileAccessError,
    FileSystemError,
    IntegrityError,
    MissingFileError,
    wrap_exception,
)  # noqa: E402
from src.evidence import sha256_file, write_manifest_for_path  # noqa: E402
from src.legal_render import render_letter_bundle  # noqa: E402
from src.logging_config import get_logger
from src.ssot_csv import append_row  # noqa: E402

# Tracing support (optional - degrades gracefully)
try:
    from src.tracing import get_tracer

    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False


logger = get_logger(__name__)


def _project_root() -> Path:
    # Contract: project root = Path(__file__).resolve().parents[1]
    return Path(__file__).resolve().parents[1]


def _resolve_user_path(root: Path, ssot_root: Path, path_str: str) -> Path:
    p = Path(path_str)
    if p.is_absolute():
        return p.resolve()
    # Prefer ssot_root-relative for SSOT artifact paths
    candidate = (ssot_root / p).resolve()
    if candidate.exists():
        return candidate
    return (root / p).resolve()


def _iter_files(path: Path) -> Iterable[Path]:
    """Iterate files recursively, skipping common build/output directories."""
    # Safety: Denylist for recursive scanning
    denylist = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        "reports",
        "output",
        "out",
        "backup",
        "node_modules",
        "dist",
        "build",
        ".pytest_cache",
        ".mypy_cache",
    }

    if path.is_file():
        yield path
        return

    if path.is_dir():
        # Use os.walk for control over recursion
        for root, dirs, files in os.walk(path):
            # Modify dirs in-place to skip denylisted directories
            dirs[:] = [d for d in dirs if d not in denylist]

            # Sort for determinism
            dirs.sort()

            for f in sorted(files):
                yield Path(root) / f


def _load_schema_required(schema_path: Path) -> list[str]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    required = schema.get("required")
    if not isinstance(required, list) or not all(isinstance(x, str) for x in required):
        raise ValueError(f"Invalid schema.required in {schema_path}")
    return list(required)


def ensure_csv_has_columns(csv_path: Path, required_columns: list[str], extra_columns: list[str]) -> None:
    """Migration-safe header extension.

    - Never overwrites existing data.
    - Validates required prefix.
    - Appends missing extra columns at the end.
    """

    csv_path.parent.mkdir(parents=True, exist_ok=True)

    if not csv_path.exists():
        header = required_columns + [c for c in extra_columns if c not in required_columns]
        csv_path.write_text(",".join(header) + "\n", encoding="utf-8")
        return

    raw = csv_path.read_text(encoding="utf-8")
    if not raw.strip():
        header = required_columns + [c for c in extra_columns if c not in required_columns]
        csv_path.write_text(",".join(header) + "\n", encoding="utf-8")
        return

    lines = raw.splitlines(True)
    header_line = lines[0]
    existing_cols = [c.strip() for c in header_line.strip().split(",") if c.strip()]

    if existing_cols[: len(required_columns)] != required_columns:
        raise ValueError(
            "legal_cases.csv header does not match required schema prefix. "
            f"Expected prefix={required_columns}, got={existing_cols[: len(required_columns)]}"
        )

    to_add = [c for c in extra_columns if c not in existing_cols]
    if not to_add:
        return

    new_cols = existing_cols + to_add
    lines[0] = ",".join(new_cols) + "\n"
    csv_path.write_text("".join(lines), encoding="utf-8")


def _read_registry_row_by_case_id(csv_path: Path, case_id: str) -> dict[str, str] | None:
    try:
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rid = (row.get("id") or "").strip()
                if rid == case_id:
                    return {k: (v or "") for k, v in row.items()}
                alt = (row.get("CASE_ID") or "").strip()
                if alt and alt == case_id:
                    return {k: (v or "") for k, v in row.items()}
        return None
    except FileNotFoundError as e:
        ctx = ErrorContext(
            file_path=str(csv_path),
            function_name="_read_registry_row_by_case_id",
            affected_data={"case_id": case_id},
        )
        raise wrap_exception(
            e, f"Registry file not found: {csv_path}", error_class=MissingFileError, context=ctx
        ) from e
    except (PermissionError, OSError) as e:
        ctx = ErrorContext(
            file_path=str(csv_path),
            function_name="_read_registry_row_by_case_id",
            affected_data={"case_id": case_id},
        )
        raise wrap_exception(
            e, f"Cannot read registry {csv_path}: {e}", error_class=FileAccessError, context=ctx
        ) from e


def _find_outbox_case_dirs(root: Path, case_id: str) -> list[Path]:
    outbox_root = (root / "data" / "outbox").resolve()
    if not outbox_root.exists():
        return []
    dirs: list[Path] = []
    for p in sorted(outbox_root.rglob("*")):
        if p.is_dir() and p.name == case_id:
            dirs.append(p.resolve())
    return dirs


def _parse_attachments_from_response_manifest(manifest_path: Path) -> list[Path]:
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        # FAIL-FAST: Corrupt manifest implies integrity breach
        ctx = ErrorContext(
            file_path=str(manifest_path),
            function_name="_parse_attachments_from_response_manifest",
            affected_data={"error": str(e)},
        )
        raise IntegrityError(
            f"Failed to parse response manifest {manifest_path}: {e}",
            context=ctx,
        ) from e

    ctx = payload.get("context")
    if not isinstance(ctx, dict):
        return []

    attachments = ctx.get("attachments")
    if attachments is None:
        return []

    results: list[Path] = []

    root = _project_root()

    def add_path(p: Any) -> None:
        if isinstance(p, str) and p.strip():
            pp = Path(p)
            results.append(pp.resolve() if pp.is_absolute() else (root / pp).resolve())

    if isinstance(attachments, list):
        for item in attachments:
            if isinstance(item, str):
                add_path(item)
            elif isinstance(item, dict):
                # Prefer absolute debug path if present, else use privacy-safe path.
                add_path(item.get("path_abs") or item.get("path") or item.get("path_rel"))
                add_path(item.get("file"))
    elif isinstance(attachments, dict):
        for _, item in attachments.items():
            if isinstance(item, str):
                add_path(item)
            elif isinstance(item, dict):
                add_path(item.get("path_abs") or item.get("path") or item.get("path_rel"))
                add_path(item.get("file"))

    return [p for p in results if p]


def _compute_hashes(casepack_root: Path, *, exclude_rel_prefixes: list[str] | None = None) -> dict[str, str]:
    exclude_rel_prefixes = exclude_rel_prefixes or []
    hashes: dict[str, str] = {}
    for p in sorted(casepack_root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(casepack_root).as_posix()
        if rel == "00_INDEX/HASHES.sha256":
            continue
        if any(rel.startswith(prefix) for prefix in exclude_rel_prefixes):
            continue
        hashes[rel] = sha256_file(p)
    return hashes


def _write_hashes_sha256(casepack_root: Path, hashes: dict[str, str]) -> Path:
    hashes_path = (casepack_root / "00_INDEX" / "HASHES.sha256").resolve()
    hashes_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{hashes[rel]}  {rel}\n" for rel in sorted(hashes.keys())]
    hashes_path.write_text("".join(lines), encoding="utf-8")
    return hashes_path


def _write_inventory_csv(casepack_root: Path, file_rows: list[dict[str, str]]) -> None:
    inv_path = (casepack_root / "00_INDEX" / "FILE_INVENTORY.csv").resolve()
    inv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["dest_rel", "bytes", "sha256", "source_path", "description"]
    with inv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in file_rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def _write_index_md(
    casepack_root: Path, case_id: str, case_row: dict[str, str], file_rows: list[dict[str, str]]
) -> None:
    idx_path = (casepack_root / "00_INDEX" / "CASEPACK_INDEX.md").resolve()
    idx_path.parent.mkdir(parents=True, exist_ok=True)

    meta_lines = [
        f"# CASEPACK {case_id}\n",
        "\n",
        "## Case Metadata\n",
        f"- authority: {case_row.get('authority', '').strip()}\n",
        f"- aktenzeichen: {case_row.get('aktenzeichen', '').strip()}\n",
        f"- deadline: {case_row.get('deadline', '').strip()}\n",
        f"- doc_type: {case_row.get('doc_type', '').strip()}\n",
        f"- created_at: {case_row.get('created_at', '').strip()}\n",
        "\n",
        "## Files\n",
    ]

    file_lines: list[str] = []
    for r in sorted(file_rows, key=lambda x: x.get("dest_rel", "")):
        file_lines.append(
            f"- {r.get('dest_rel', '')} | {r.get('sha256', '')} | {r.get('description', '')} | {r.get('source_path', '')}\n"
        )

    idx_path.write_text("".join(meta_lines + file_lines), encoding="utf-8")


def _make_zip_deterministic(zip_path: Path, casepack_root: Path, case_id: str, include_rel_prefix: str) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)

    # Deterministic ordering + deterministic timestamps in zip entries.
    fixed_dt = (1980, 1, 1, 0, 0, 0)

    def should_include(p: Path) -> bool:
        if not p.is_file():
            return False
        # never include the export zip itself
        if p.resolve() == zip_path.resolve():
            return False
        rel = p.relative_to(casepack_root).as_posix()
        # exclude hashes from zip to avoid circular hashing (HASHES contains zip hash)
        if rel == "00_INDEX/HASHES.sha256":
            return False
        # exclude 99_EXPORT entirely
        return not rel.startswith("99_EXPORT/")

    files = [p for p in sorted(casepack_root.rglob("*")) if should_include(p)]

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            rel = p.relative_to(casepack_root).as_posix()
            arcname = f"{include_rel_prefix}/{rel}" if include_rel_prefix else rel
            info = zipfile.ZipInfo(arcname)
            info.date_time = fixed_dt
            info.compress_type = zipfile.ZIP_DEFLATED
            with p.open("rb") as f:
                zf.writestr(info, f.read())


def _maybe_write_pdf_cover(casepack_root: Path, case_id: str, case_row: dict[str, str]) -> Path | None:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except Exception:
        return None

    pdf_path = (casepack_root / "01_LETTER" / "cover_sheet.pdf").resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    width, height = A4

    c.setTitle(f"CASEPACK {case_id}")
    c.setFont("Helvetica-Bold", 14)
    c.drawString(48, height - 72, "Case Pack Cover Sheet")

    c.setFont("Helvetica", 11)
    y = height - 110
    lines = [
        ("case-id", case_id),
        ("authority", (case_row.get("authority") or "").strip()),
        ("aktenzeichen", (case_row.get("aktenzeichen") or "").strip()),
        ("deadline", (case_row.get("deadline") or "").strip()),
        ("doc_type", (case_row.get("doc_type") or "").strip()),
        ("created_at", (case_row.get("created_at") or "").strip()),
    ]
    for k, v in lines:
        c.drawString(48, y, f"{k}: {v}")
        y -= 18

    c.showPage()
    c.save()
    return pdf_path


@dataclass(frozen=True)
class CasePackResult:
    casepack_root: Path
    export_zip: Path
    manifest_json: Path


def build_case_pack(
    *,
    case_id: str,
    ssot_root: Path,
    out_dir: Path,
    include_statepack: bool = False,
    pdf: bool = False,
) -> CasePackResult:
    # Start tracing span for entire case_pack build
    if _tracing_available and _tracer:
        with _tracer.start_as_current_span("build_case_pack") as span:
            span.set_attribute("case_id", case_id)
            span.set_attribute("include_statepack", include_statepack)
            span.set_attribute("pdf", pdf)
            return _build_case_pack_impl(
                case_id=case_id,
                ssot_root=ssot_root,
                out_dir=out_dir,
                include_statepack=include_statepack,
                pdf=pdf,
            )
    else:
        return _build_case_pack_impl(
            case_id=case_id,
            ssot_root=ssot_root,
            out_dir=out_dir,
            include_statepack=include_statepack,
            pdf=pdf,
        )


def _build_case_pack_impl(
    *,
    case_id: str,
    ssot_root: Path,
    out_dir: Path,
    include_statepack: bool = False,
    pdf: bool = False,
) -> CasePackResult:
    """Implementation of build_case_pack (separated for tracing wrapper)."""
    root = _project_root()
    ssot_root = ssot_root.resolve()
    out_dir = out_dir.resolve()

    registry_path = (ssot_root / "registers" / "legal_cases.csv").resolve()

    case_row = _read_registry_row_by_case_id(registry_path, case_id)
    if not case_row:
        raise ValueError(f"Case not found in registry: {registry_path} (case-id={case_id})")

    casepack_root = (out_dir / "casepacks" / case_id).resolve()
    idx_dir = (casepack_root / "00_INDEX").resolve()
    letter_dir = (casepack_root / "01_LETTER").resolve()
    att_dir = (casepack_root / "02_ATTACHMENTS").resolve()
    ev_dir = (casepack_root / "03_EVIDENCE").resolve()
    export_dir = (casepack_root / "99_EXPORT").resolve()

    for d in (idx_dir, letter_dir, att_dir, ev_dir, export_dir):
        d.mkdir(parents=True, exist_ok=True)

    selected_sources: list[Path] = []

    # Main artifact
    artifact_path_raw = (case_row.get("artifact_path") or "").strip()
    if artifact_path_raw:
        p = _resolve_user_path(root, ssot_root, artifact_path_raw)
        if p.exists():
            selected_sources.extend(list(_iter_files(p)))

    # Outbox folders matching case id
    outbox_dirs = _find_outbox_case_dirs(root, case_id)
    for d in outbox_dirs:
        selected_sources.extend(list(_iter_files(d)))

    # Attachments referenced via response.manifest.json context.attachments
    response_manifests: list[Path] = []
    for p in selected_sources:
        if p.name == "response.manifest.json":
            response_manifests.append(p)

    for mf in sorted(set(response_manifests)):
        for ap in _parse_attachments_from_response_manifest(mf):
            # attachment paths in manifests may be absolute or relative to repo root
            rp = ap
            if not rp.is_absolute():
                rp = (root / rp).resolve()
            if rp.exists():
                selected_sources.extend(list(_iter_files(rp)))

    # extra_paths from registry
    extra_raw = (case_row.get("extra_paths") or "").strip()
    if extra_raw:
        for part in [p.strip() for p in extra_raw.split(";") if p.strip()]:
            ep = _resolve_user_path(root, ssot_root, part)
            if ep.exists():
                selected_sources.extend(list(_iter_files(ep)))

    # include_statepack: attach the newest lexicographic statepack*.zip under output/
    if include_statepack:
        statepacks = sorted((root / "output").glob("statepack*.zip"))
        if statepacks:
            selected_sources.append(statepacks[-1].resolve())

    # De-dupe deterministically
    unique_sources: list[Path] = []
    seen: set[str] = set()
    for p in sorted({x.resolve() for x in selected_sources}, key=lambda x: str(x).lower()):
        key = str(p)
        if key in seen:
            continue
        seen.add(key)
        unique_sources.append(p)

    # Letter selection / placeholder
    letter_src: Path | None = None
    for p in unique_sources:
        if p.name.lower() == "anschreiben_email.txt":
            letter_src = p
            break

    letter_dest = (letter_dir / "anschreiben_email.txt").resolve()
    if letter_src and letter_src.exists():
        shutil.copyfile(letter_src, letter_dest)
    else:
        placeholder = "\n".join(
            [
                f"CASEPACK {case_id}",
                f"Authority: {(case_row.get('authority') or '').strip()}",
                f"Aktenzeichen: {(case_row.get('aktenzeichen') or '').strip()}",
                f"Deadline: {(case_row.get('deadline') or '').strip()}",
                f"Doc Type: {(case_row.get('doc_type') or '').strip()}",
                "",
                "[DRAFT] Anschreiben Email (placeholder)",
                "",
                "Sehr geehrte Damen und Herren,",
                "",
                "(Bitte Text ergänzen.)",
                "",
                "Mit freundlichen Grüßen",
                "",
            ]
        )
        letter_dest.write_text(placeholder + "\n", encoding="utf-8")

    # Optional PDF cover sheet
    pdf_path: Path | None = None
    if pdf:
        pdf_path = _maybe_write_pdf_cover(casepack_root, case_id, case_row)

    dest_source_map: dict[str, str] = {}
    dest_source_map[letter_dest.relative_to(casepack_root).as_posix()] = str(letter_src.resolve()) if letter_src else ""
    if pdf_path:
        dest_source_map[pdf_path.relative_to(casepack_root).as_posix()] = ""

    # Copy evidence manifests into 03_EVIDENCE
    evidence_sources: list[Path] = []
    for p in unique_sources:
        if p.name.endswith(".manifest.json") or p.name.endswith(".manifest.sha256"):
            evidence_sources.append(p)

    # Also include manifest pairs next to main artifact if present
    if artifact_path_raw:
        ap = _resolve_user_path(root, ssot_root, artifact_path_raw)
        if ap.exists():
            mj = ap.parent / f"{ap.stem}.manifest.json"
            ms = ap.parent / f"{ap.stem}.manifest.sha256"
            if mj.exists():
                evidence_sources.append(mj)
            if ms.exists():
                evidence_sources.append(ms)

    evidence_sources = sorted({p.resolve() for p in evidence_sources}, key=lambda x: str(x).lower())
    evidence_map: dict[str, Path] = {}
    for p in evidence_sources:
        dest = (ev_dir / p.name).resolve()
        shutil.copyfile(p, dest)
        evidence_map[str(p)] = dest
        dest_source_map[dest.relative_to(casepack_root).as_posix()] = str(p.resolve())

    # Copy attachments into 02_ATTACHMENTS (excluding evidence and letter)
    attachment_sources: list[Path] = []
    for p in unique_sources:
        if not p.exists() or not p.is_file():
            continue
        if letter_src and p.resolve() == letter_src.resolve():
            continue
        if p.name.endswith(".manifest.json") or p.name.endswith(".manifest.sha256"):
            continue
        attachment_sources.append(p)

    attachment_sources = sorted({p.resolve() for p in attachment_sources}, key=lambda x: str(x).lower())

    attachment_rows: list[tuple[Path, Path]] = []
    for i, src in enumerate(attachment_sources, start=1):
        dest_name = f"A{i:03d}_{src.name}"
        dest = (att_dir / dest_name).resolve()
        shutil.copyfile(src, dest)
        attachment_rows.append((src, dest))
        dest_source_map[dest.relative_to(casepack_root).as_posix()] = str(src.resolve())

    # Build payload file rows for INDEX/INVENTORY (do not include the index files themselves).
    payload_hashes = _compute_hashes(
        casepack_root,
        exclude_rel_prefixes=["00_INDEX/"],
    )

    payload_rows: list[dict[str, str]] = []
    for rel, h in sorted(payload_hashes.items()):
        dest = (casepack_root / rel).resolve()
        payload_rows.append(
            {
                "dest_rel": rel,
                "bytes": str(dest.stat().st_size if dest.exists() else 0),
                "sha256": h,
                "source_path": dest_source_map.get(rel, ""),
                "description": "letter"
                if rel.startswith("01_LETTER/")
                else ("evidence" if rel.startswith("03_EVIDENCE/") else "attachment"),
            }
        )

    _write_inventory_csv(casepack_root, payload_rows)
    _write_index_md(casepack_root, case_id, case_row, payload_rows)

    # Plan export zip path early (manifest references it). The ZIP is created later.
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    export_zip = (export_dir / f"CASEPACK_{case_id}_{stamp}.zip").resolve()

    # Casepack manifest (explicit name)
    manifest_json = (idx_dir / "casepack.manifest.json").resolve()
    all_hashes_pre_manifest = _compute_hashes(casepack_root)

    # Avoid self-referential hashing in the manifest itself.
    hashes_for_manifest = {
        k: v for k, v in all_hashes_pre_manifest.items() if k not in ("00_INDEX/casepack.manifest.json",)
    }

    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "generated_at": datetime.now().isoformat(),
        "case_id": case_id,
        "inputs": {
            "ssot_root": str(ssot_root),
            "registry": str(registry_path),
            "registry_row": case_row,
        },
        "selection": {
            "artifact_path": artifact_path_raw,
            "outbox_case_dirs": [str(p) for p in outbox_dirs],
            "extra_paths": [p.strip() for p in extra_raw.split(";") if p.strip()] if extra_raw else [],
            "include_statepack": include_statepack,
            "pdf": pdf,
        },
        "outputs": {
            "casepack_root": str(casepack_root),
            "export_zip": str(export_zip),
        },
        "hashes": hashes_for_manifest,
    }

    manifest_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest_sha_path = (idx_dir / "casepack.manifest.sha256").resolve()
    manifest_sha_path.write_text(sha256_file(manifest_json) + "\n", encoding="utf-8")

    # --- COMPLIANCE: Build inventory.json and chain.json, write manifests, include in ZIP ---
    # Import compliance modules
    import sys

    sys.path.insert(0, str((Path(__file__).parent / "compliance").resolve()))
    from chain import build_chain
    from inventory import build_inventory

    # Build inventory.json
    inventory_json = (idx_dir / "inventory.json").resolve()
    inventory_obj = build_inventory(casepack_root, casepack_root, debug_paths=False)
    inventory_json.write_text(json.dumps(inventory_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Manifest for inventory.json
    inventory_manifest = idx_dir / "inventory.manifest.json"
    inventory_manifest.write_text(
        json.dumps(
            {
                "path": str(inventory_json.relative_to(casepack_root)),
                "sha256": sha256_file(inventory_json),
                "bytes": inventory_json.stat().st_size,
                "created_at": datetime.now().isoformat(),
                "kind": "inventory",
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    # SHA for manifest
    inventory_manifest_sha = idx_dir / "inventory.manifest.sha256"
    inventory_manifest_sha.write_text(sha256_file(inventory_manifest) + "\n", encoding="utf-8")

    # Build chain.json
    chain_json = (idx_dir / "chain.json").resolve()
    chain_obj = build_chain(inventory_obj, case_id=case_id)
    chain_json.write_text(json.dumps(chain_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Manifest for chain.json
    chain_manifest = idx_dir / "chain.manifest.json"
    chain_manifest.write_text(
        json.dumps(
            {
                "path": str(chain_json.relative_to(casepack_root)),
                "sha256": sha256_file(chain_json),
                "bytes": chain_json.stat().st_size,
                "created_at": datetime.now().isoformat(),
                "kind": "chain",
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    # SHA for manifest
    chain_manifest_sha = idx_dir / "chain.manifest.sha256"
    chain_manifest_sha.write_text(sha256_file(chain_manifest) + "\n", encoding="utf-8")

    # All compliance artifacts are now present in 00_INDEX and will be included in ZIP

    # Export zip (deterministic contents). NOTE: ZIP excludes HASHES.sha256 to avoid circular hashing.
    _make_zip_deterministic(export_zip, casepack_root, case_id, include_rel_prefix="")

    # Final HASHES.sha256 (excludes itself; includes zip, index, inventory, manifest)
    final_hashes = _compute_hashes(casepack_root)
    _write_hashes_sha256(casepack_root, final_hashes)

    return CasePackResult(casepack_root=casepack_root, export_zip=export_zip, manifest_json=manifest_json)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m src.case_pack", description="Build standardized legal CASEPACK zip")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--case-id", help="Case id (matches legal_cases.csv id)")
    g.add_argument("--from-msg", dest="from_msg", help="Resolve case by outbox msg id (matches legal_cases.csv source)")
    p.add_argument("--ssot-root", required=True)
    p.add_argument(
        "--out",
        default=None,
        help="Output base dir (default: output/cases/<case_id>)",
    )
    return p


def _find_outbox_msg_dir(root: Path, msg_id: str) -> Path | None:
    outbox_root = (root / "data" / "outbox").resolve()
    if not outbox_root.exists():
        return None
    hits: list[Path] = []
    for p in sorted(outbox_root.rglob("*")):
        if p.is_dir() and p.name == msg_id:
            hits.append(p.resolve())
    return hits[0] if hits else None


def _read_registry_row_by_source(csv_path: Path, source_value: str) -> dict[str, str] | None:
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            src = (row.get("source") or "").strip()
            if src == source_value:
                return {k: (v or "") for k, v in row.items()}
    return None


def _parse_due_date_from_text(text: str) -> str | None:
    m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text)
    if not m:
        return None
    return m.group(1)


def _parse_due_date_from_outbox(root: Path, outbox_msg_dir: Path) -> str | None:
    resp = outbox_msg_dir / "response.json"
    if resp.exists():
        try:
            payload = json.loads(resp.read_text(encoding="utf-8"))
        except Exception:
            payload = {}
        header = payload.get("header") if isinstance(payload.get("header"), dict) else {}
        for key in ("DUE", "DEADLINE"):
            v = str(header.get(key) or "").strip()
            if v and re.match(r"^\d{4}-\d{2}-\d{2}$", v):
                return v
        # Tag-style fallback: DUE:YYYY-MM-DD anywhere in response
        raw = json.dumps(payload, ensure_ascii=False)
        m = re.search(r"\bDUE:(\d{4}-\d{2}-\d{2})\b", raw)
        if m:
            return m.group(1)

    mf = outbox_msg_dir / "response.manifest.json"
    if mf.exists():
        try:
            raw = mf.read_text(encoding="utf-8")
        except Exception:
            raw = ""
        m = re.search(r"\bDUE:(\d{4}-\d{2}-\d{2})\b", raw)
        if m:
            return m.group(1)

    return None


@dataclass(frozen=True)
class LegalCasePackResult:
    case_id: str
    out_dir: Path
    zip_path: Path
    summary_json: Path
    chain_json: Path


def _make_zip_deterministic_v2(zip_path: Path, base_dir: Path, include_rel_paths: list[str]) -> None:
    fixed_dt = (1980, 1, 1, 0, 0, 0)

    files: list[Path] = []
    for rel in include_rel_paths:
        p = (base_dir / rel).resolve()
        if p.is_dir():
            for x in sorted(p.rglob("*")):
                if x.is_file():
                    files.append(x)
        elif p.is_file():
            files.append(p)

    # De-dupe + deterministic ordering
    unique = sorted({p.resolve() for p in files if p.exists()}, key=lambda x: str(x).lower())

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in unique:
            rel = p.relative_to(base_dir).as_posix()
            info = zipfile.ZipInfo(rel)
            info.date_time = fixed_dt
            info.compress_type = zipfile.ZIP_DEFLATED
            with p.open("rb") as f:
                zf.writestr(info, f.read())


def build_legal_case_pack_v2(
    *, ssot_root: Path, case_id: str, from_msg: str | None, out_dir: Path
) -> LegalCasePackResult:
    root = _project_root()
    ssot_root = ssot_root.resolve()
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = (out_dir / run_ts).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)

    registry_path = (ssot_root / "registers" / "legal_cases.csv").resolve()
    if not registry_path.exists():
        raise FileNotFoundError(f"Missing legal_cases registry: {registry_path}")

    case_row = _read_registry_row_by_case_id(registry_path, case_id)
    if not case_row and from_msg:
        case_row = _read_registry_row_by_source(registry_path, from_msg)
        if case_row:
            case_id = (case_row.get("id") or case_id).strip() or case_id

    if not case_row:
        raise ValueError(f"Case not found in registry: {registry_path} (case-id={case_id})")

    outbox_msg_dir: Path | None = None
    if from_msg:
        outbox_msg_dir = _find_outbox_msg_dir(root, from_msg)

    attachments: list[Path] = []
    if outbox_msg_dir:
        mf = outbox_msg_dir / "response.manifest.json"
        if mf.exists():
            attachments = _parse_attachments_from_response_manifest(mf)

    attachments_dir = (run_dir / "02_ATTACHMENTS").resolve()
    manifests_dir = (run_dir / "manifests").resolve()
    attachments_dir.mkdir(parents=True, exist_ok=True)
    manifests_dir.mkdir(parents=True, exist_ok=True)

    copied_attachments: list[Path] = []
    for src in sorted({p.resolve() for p in attachments if p.exists() and p.is_file()}, key=lambda x: str(x).lower()):
        dest = (attachments_dir / src.name).resolve()
        shutil.copyfile(src, dest)
        copied_attachments.append(dest)

    due_date: str | None = None
    deadline_raw = str(case_row.get("deadline") or "").strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", deadline_raw):
        due_date = deadline_raw
    elif outbox_msg_dir:
        due_date = _parse_due_date_from_outbox(root, outbox_msg_dir)
    else:
        due_date = _parse_due_date_from_text(deadline_raw)

    render_dir = Path(tempfile.mkdtemp(prefix="legal_render_", dir=str(out_dir)))
    try:
        template_path = (root / "01_SYSTEM" / "templates" / "legal" / "DIN5008_Anschreiben.md").resolve()

        recipient_name = (case_row.get("recipient_name") or "").strip() or (case_row.get("authority") or "").strip()
        recipient_address = (case_row.get("recipient_address") or "").strip()
        subject = (case_row.get("subject") or "").strip() or (case_row.get("title") or "").strip()
        reference_line = (case_row.get("aktenzeichen") or "").strip()
        if reference_line:
            reference_line = f"Aktenzeichen: {reference_line}"

        body = (
            "Hiermit uebersende ich Ihnen ein Anschreiben zum Vorgang.\n\n"
            "Bitte bestaetigen Sie den Eingang und teilen Sie mir ggf. weitere benoetigte Unterlagen mit."
        )

        letter_data: dict[str, Any] = {
            "sender_name": "",
            "sender_address": "",
            "sender_email": "",
            "sender_phone": "",
            "recipient_name": recipient_name,
            "recipient_address": recipient_address,
            "place": "",
            "date": date_type.today().isoformat(),
            "subject": subject,
            "reference_line": reference_line,
            "body": body,
            "attachments": [{"name": p.name} for p in copied_attachments],
            "signature_name": "",
        }

        rr = render_letter_bundle(
            template_path=template_path, data=letter_data, out_dir=render_dir, pdf=True, docx=False
        )
        if rr.pdf is None or not rr.pdf.exists():
            raise RuntimeError("Expected PDF output from legal_render")

        letter_pdf = (run_dir / "letter.pdf").resolve()
        email_body_txt = (run_dir / "email_body.txt").resolve()
        shutil.copyfile(rr.pdf, letter_pdf)
        shutil.copyfile(rr.email_body_txt, email_body_txt)

        write_manifest_for_path(
            target_path=letter_pdf,
            artifacts=[letter_pdf],
            context={"case_id": case_id, "kind": "letter_pdf"},
            manifest_dir=manifests_dir,
            manifest_stem="letter",
        )
        write_manifest_for_path(
            target_path=email_body_txt,
            artifacts=[email_body_txt],
            context={"case_id": case_id, "kind": "email_body_txt"},
            manifest_dir=manifests_dir,
            manifest_stem="email_body",
        )

        for a in copied_attachments:
            stem = f"att__{a.stem}"
            write_manifest_for_path(
                target_path=a,
                artifacts=[a],
                context={"case_id": case_id, "kind": "attachment"},
                manifest_dir=manifests_dir,
                manifest_stem=stem,
            )

        deadline_id: str | None = None
        if due_date:
            created_at = datetime.now().isoformat()
            deadline_id = hashlib.sha256(f"{case_id}|{due_date}".encode()).hexdigest()[:12]
            deadlines_csv = ssot_root / "registers" / "deadlines.csv"
            if deadlines_csv.exists():
                append_row(
                    ssot_root=ssot_root,
                    name="deadlines",
                    row_dict={
                        "deadline_id": deadline_id,
                        "created_at": created_at,
                        "due_date": due_date,
                        "area": "legal",
                        "priority": "P0",
                        "title": f"Case deadline: {subject}" if subject else f"Case deadline: {case_id}",
                        "source_ref": case_id,
                        "status": "open",
                        "notes": "",
                    },
                    upsert=False,
                )
            else:
                logger.warning("[WARN] deadlines registry missing: %s", deadlines_csv)

        chain_json = (run_dir / "chain.json").resolve()
        chain_payload: dict[str, Any] = {
            "schema_version": "1.0",
            "generated_at": datetime.now().isoformat(),
            "case_id": case_id,
            "artifacts": [
                {"path": "letter.pdf", "sha256": sha256_file(letter_pdf)},
                {"path": "email_body.txt", "sha256": sha256_file(email_body_txt)},
            ]
            + [{"path": f"attachments/{p.name}", "sha256": sha256_file(p)} for p in copied_attachments],
        }
        chain_json.write_text(json.dumps(chain_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        write_manifest_for_path(
            target_path=chain_json,
            artifacts=[chain_json],
            context={"case_id": case_id, "kind": "chain"},
            manifest_dir=manifests_dir,
            manifest_stem="chain",
        )

        summary_json = (run_dir / "summary.json").resolve()
        summary_payload: dict[str, Any] = {
            "schema_version": "1.0",
            "generated_at": datetime.now().isoformat(),
            "case_id": case_id,
            "ssot_root": str(ssot_root),
            "registry": str(registry_path),
            "case": {
                "authority": (case_row.get("authority") or "").strip(),
                "aktenzeichen": (case_row.get("aktenzeichen") or "").strip(),
                "doc_type": (case_row.get("doc_type") or "").strip(),
                "title": (case_row.get("title") or "").strip(),
                "status": (case_row.get("status") or "").strip(),
            },
            "due_date": due_date or "",
            "deadline_id": deadline_id or "",
            "attachments": [p.name for p in copied_attachments],
            "outputs": {
                "letter_pdf": "letter.pdf",
                "email_body_txt": "email_body.txt",
                "attachments_dir": "02_ATTACHMENTS",
                "manifests_dir": "manifests",
                "chain_json": "chain.json",
                "summary_json": "summary.json",
            },
        }
        summary_json.write_text(json.dumps(summary_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        write_manifest_for_path(
            target_path=summary_json,
            artifacts=[summary_json],
            context={"case_id": case_id, "kind": "summary"},
            manifest_dir=manifests_dir,
            manifest_stem="summary",
        )

        meta_dir = (run_dir / "00_META").resolve()
        registers_dir = (run_dir / "01_REGISTERS").resolve()
        report_dir = (run_dir / "03_REPORT").resolve()
        meta_dir.mkdir(parents=True, exist_ok=True)
        registers_dir.mkdir(parents=True, exist_ok=True)
        report_dir.mkdir(parents=True, exist_ok=True)

        branch = ""
        head_sha = ""
        try:
            branch = subprocess.check_output(
                ["git", "-C", str(root), "rev-parse", "--abbrev-ref", "HEAD"], text=True
            ).strip()
        except Exception:
            branch = ""
        try:
            head_sha = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        except Exception:
            head_sha = ""

        manifest_payload = {
            "case_id": case_id,
            "created_at": datetime.now().isoformat(),
            "git_head": head_sha,
            "branch": branch,
            "tool_versions": {
                "python": sys.version,
            },
            "outputs": {
                "letter_pdf": "letter.pdf",
                "email_body_txt": "email_body.txt",
                "attachments_dir": "02_ATTACHMENTS",
                "manifests_dir": "manifests",
                "chain_json": "chain.json",
                "summary_json": "summary.json",
            },
        }
        (meta_dir / "manifest.json").write_text(
            json.dumps(manifest_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

        def _write_subset(csv_path: Path, key: str, value: str, dest: Path) -> None:
            if not csv_path.exists():
                return
            with csv_path.open("r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            if not rows:
                return
            header = rows[0].keys()
            filtered = [r for r in rows if (r.get(key) or "").strip() == value]
            if not filtered:
                filtered = rows
            with dest.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=header)
                writer.writeheader()
                for r in filtered:
                    writer.writerow(r)

        _write_subset(registry_path, "id", case_id, registers_dir / "legal_cases.csv")
        deadlines_path = (ssot_root / "registers" / "deadlines.csv").resolve()
        _write_subset(deadlines_path, "source_ref", case_id, registers_dir / "deadlines.csv")

        def _collect_case_folder(path: Path) -> list[Path]:
            if not path.exists():
                return []
            return [p for p in sorted(path.rglob("*")) if p.is_file()]

        attach_sources: list[tuple[str, list[Path]]] = []
        primary = _collect_case_folder(root / "01_SYSTEM" / "cases" / case_id)
        if primary:
            attach_sources.append(("01_SYSTEM", primary))
        fallback = _collect_case_folder(root / "00_INBOX" / "BEHOERDEN" / case_id)
        if fallback:
            attach_sources.append(("00_INBOX", fallback))
        if copied_attachments:
            attach_sources.append(("outbox", copied_attachments))

        copied_case_files: list[Path] = []
        for src_label, paths in attach_sources:
            for p in paths:
                rel_name = f"{src_label}_{p.name}"
                dest = attachments_dir / rel_name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, dest)
                copied_case_files.append(dest)

        lines = [
            f"# CasePack {case_id}",
            "",
            f"- Created: {datetime.now().isoformat()}",
            f"- Git head: {head_sha}",
            f"- Branch: {branch}",
            f"- Due date: {due_date or 'n/a'}",
            "",
            "## Attachments",
        ]
        if copied_case_files:
            for p in copied_case_files:
                lines.append(f"- {p.name}")
        else:
            lines.append("- (none found; checked 01_SYSTEM/cases and 00_INBOX/BEHOERDEN)")
        lines += [
            "",
            "## Registers",
            "- legal_cases.csv (filtered)",
            "- deadlines.csv (filtered)",
            "",
            "## Notes",
            "- Generated by case_pack v2",
        ]
        (meta_dir / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

        report_lines = [
            f"# CasePack Report ({case_id})",
            "",
            "## Case",
            f"- Case ID: {case_id}",
            f"- Title: {(case_row.get('title') or '').strip()}",
            f"- Authority: {(case_row.get('authority') or '').strip()}",
            f"- Aktenzeichen: {(case_row.get('aktenzeichen') or '').strip()}",
            f"- Status: {(case_row.get('status') or '').strip()}",
            f"- Due date: {due_date or 'n/a'}",
            "",
            "## Attachments",
        ]
        if copied_case_files:
            for p in copied_case_files:
                report_lines.append(f"- {p.name}")
        else:
            report_lines.append("- none found")
        report_lines += [
            "",
            "## Next Actions",
            "- Review attachments and send to authority.",
            "- Update registers if new info arrives.",
        ]
        (report_dir / "casepack_report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")

        zip_path = (out_dir / f"CASEPACK_{case_id}_{run_ts}.zip").resolve()
        include_list = [
            "00_META",
            "01_REGISTERS",
            "02_ATTACHMENTS",
            "03_REPORT",
            "letter.pdf",
            "email_body.txt",
            "manifests",
            "chain.json",
            "summary.json",
        ]
        _make_zip_deterministic_v2(
            zip_path,
            run_dir,
            include_rel_paths=include_list,
        )
        write_manifest_for_path(
            target_path=zip_path,
            artifacts=[zip_path],
            context={"case_id": case_id, "kind": "casepack_zip"},
            manifest_dir=manifests_dir,
            manifest_stem="casepack",
        )

        if not zip_path.exists():
            raise RuntimeError(f"Casepack zip missing: {zip_path}")
        if zip_path.stat().st_size < 1024:
            raise RuntimeError(f"Casepack zip too small: {zip_path.stat().st_size} bytes")
        with zipfile.ZipFile(zip_path, "r") as zf:
            if len(zf.infolist()) == 0:
                raise RuntimeError(f"Casepack zip empty: {zip_path}")

        last_json = out_dir / "casepack_last.json"
        with zipfile.ZipFile(zip_path, "r") as zf:
            entries_count = len(zf.infolist())
        last_payload = {
            "case_id": case_id,
            "path": str(zip_path),
            "bytes": zip_path.stat().st_size,
            "entries": entries_count,
            "ts": datetime.now().isoformat(),
        }
        last_json.write_text(json.dumps(last_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        return LegalCasePackResult(
            case_id=case_id,
            out_dir=out_dir,
            zip_path=zip_path,
            summary_json=summary_json,
            chain_json=chain_json,
        )
    finally:
        with contextlib.suppress(Exception):
            shutil.rmtree(render_dir)


def main() -> int:
    """Main entry point for case pack building with error handling."""
    try:
        return _main_impl()
    except ConfigError as e:
        logger.error(f"Configuration error: {e.message}")
        return e.exit_code
    except IntegrityError as e:
        logger.error(f"Integrity error: {e.message}")
        return e.exit_code
    except FileSystemError as e:
        logger.error(f"IO error: {e.message}")
        return e.exit_code
    except Exception as e:
        ctx = ErrorContext(function_name="case_pack_main")
        wrapped = wrap_exception(e, FileSystemError, context=ctx)
        logger.error(f"Unexpected error: {wrapped.message}")
        return wrapped.exit_code


def _main_impl() -> int:
    """Implementation of main (separated for error handling wrapper)."""
    args = build_parser().parse_args()

    root = _project_root()
    ssot_root = _resolve_user_path(root, root, args.ssot_root)

    case_id = str(args.case_id or "").strip()
    from_msg = str(args.from_msg or "").strip() or None

    if not case_id and not from_msg:
        ctx = ErrorContext(function_name="case_id_validation")
        raise ConfigError("Must provide --case-id or --from-msg", context=ctx)

    # Output base dir (casepack root is <out_base>/casepacks/<case_id>)
    if args.out:
        out_base = _resolve_user_path(root, root, args.out)
    else:
        out_base = (root / "output").resolve()
    if not case_id and from_msg:
        case_id = from_msg

    res = build_case_pack(
        case_id=case_id,
        ssot_root=ssot_root,
        out_dir=out_base,
        include_statepack=False,
        pdf=False,
    )

    logger.info("CASEPACK: OK")
    logger.info("case_id: %s", case_id)
    logger.info("casepack_root: %s", res.casepack_root)
    logger.info("zip: %s", res.export_zip)
    logger.info("manifest: %s", res.manifest_json)
    logger.info("CASEPACK_PATH=%s", res.export_zip)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
