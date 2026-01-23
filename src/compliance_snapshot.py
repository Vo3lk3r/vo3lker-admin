from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import sys
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date as date_type
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from src.deterministic_parallel import deterministic_map

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import settings  # noqa: E402
from src.errors import (  # noqa: E402
    ConfigError,
    FileSystemError,
    MissingFileError,
)
from src.evidence import sha256_file  # noqa: E402
from src.logging_config import get_logger  # noqa: E402
from src.paths import debug_paths_enabled, redact_path_fields  # noqa: E402
from src.run_context import run_context  # noqa: E402
from src.shared_state import SharedStateManager  # noqa: E402
from src.version import __version__  # noqa: E402

logger = get_logger(__name__)


def _parse_date(value: str) -> date_type:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as e:
        raise ValueError(f"Invalid date '{value}' (expected YYYY-MM-DD): {e}") from e


def _date_range_inclusive(start: date_type, end: date_type) -> list[date_type]:
    if end < start:
        raise ValueError("--to must be >= --from")
    cur = start
    out: list[date_type] = []
    while cur <= end:
        out.append(cur)
        cur = cur + timedelta(days=1)
    return out


def _as_abs_under_repo(path_str: str, *, repo_root: Path) -> Path:
    p = Path(path_str)
    return (p if p.is_absolute() else (repo_root / p)).resolve()


def _relpath_for_display(path: Path, *, repo_root: Path) -> str:
    try:
        return str(path.resolve().relative_to(repo_root.resolve())).replace("\\", "/")
    except Exception:
        return str(path)


def _safe_filename(text: str) -> str:
    safe: list[str] = []
    for ch in text:
        if ch.isalnum() or ch in ("_", "-", "."):
            safe.append(ch)
        else:
            safe.append("_")
    return "".join(safe) or "file"


def _iter_files(path: Path) -> Iterable[Path]:
    """Iterate files recursively, skipping common build/output directories."""

    if path.is_file():
        yield path
        return

    if path.is_dir():
        # Use os.walk for control over recursion
        for root, dirs, files in os.walk(path):
            # Modify dirs in-place to skip denylisted directories
            dirs[:] = [d for d in dirs if d not in settings.denylist]

            # Sort for determinism
            dirs.sort()

            for f in sorted(files):
                yield Path(root) / f


def _compute_hashes(packet_root: Path, *, exclude_rel_prefixes: list[str] | None = None) -> dict[str, str]:
    exclude_rel_prefixes = exclude_rel_prefixes or []
    hashes: dict[str, str] = {}
    for p in sorted(packet_root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(packet_root).as_posix()
        if rel == "00_INDEX/HASHES.sha256":
            continue
        if any(rel.startswith(prefix) for prefix in exclude_rel_prefixes):
            continue
        hashes[rel] = sha256_file(p)
    return hashes


def _write_hashes_sha256(packet_root: Path, hashes: dict[str, str]) -> Path:
    hashes_path = (packet_root / "00_INDEX" / "HASHES.sha256").resolve()
    hashes_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{hashes[rel]}  {rel}\n" for rel in sorted(hashes.keys())]
    hashes_path.write_text("".join(lines), encoding="utf-8")
    return hashes_path


def _write_inventory_csv(packet_root: Path, file_rows: list[dict[str, str]]) -> Path:
    inv_path = (packet_root / "00_INDEX" / "FILE_INVENTORY.csv").resolve()
    inv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["dest_rel", "bytes", "sha256", "source_path", "description"]
    with inv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in file_rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    return inv_path


def _write_index_md(
    packet_root: Path,
    *,
    from_date: str,
    to_date: str,
    created_at_iso: str,
    ssot_root_display: str,
    run_count: int,
    message_count: int,
    artifact_count: int,
    registry_summary: list[tuple[str, dict[str, int]]],
    statepack_ref: dict[str, str] | None,
) -> Path:
    idx_path = (packet_root / "00_INDEX" / "COMPLIANCE_INDEX.md").resolve()
    idx_path.parent.mkdir(parents=True, exist_ok=True)

    lines: list[str] = []
    lines.append(f"# COMPLIANCE SNAPSHOT — {from_date} … {to_date}")
    lines.append("")
    lines.append(f"Created at {created_at_iso}")
    lines.append(f"SSOT root {ssot_root_display}")
    lines.append("")

    lines.append("## Totals")
    lines.append(f"- run_count: {run_count}")
    lines.append(f"- message_count: {message_count}")
    lines.append(f"- artifact_count: {artifact_count}")
    lines.append("")

    lines.append("## Registry Changes (from digests)")
    if registry_summary:
        for register_name, counts in registry_summary:
            added = counts.get("append", 0)
            updated = counts.get("update", 0)
            closed = counts.get("close", 0)
            lines.append(f"- {register_name}: added={added} updated={updated} closed={closed}")
    else:
        lines.append("- (none)")
    lines.append("")

    lines.append("## Integrity")
    lines.append("- See: 00_INDEX/HASHES.sha256")
    lines.append("- See: 00_INDEX/FILE_INVENTORY.csv")
    lines.append("")

    lines.append("## Statepack Reference")
    if statepack_ref:
        lines.append(f"- path: {statepack_ref.get('path', '')}")
        lines.append(f"- sha256: {statepack_ref.get('sha256', '')}")
    else:
        lines.append("- (none)")
    lines.append("")

    idx_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return idx_path


def _make_zip_deterministic(zip_path: Path, packet_root: Path, include_rel_prefix: str) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)

    fixed_dt = (1980, 1, 1, 0, 0, 0)

    def should_include(p: Path) -> bool:
        if not p.is_file():
            return False
        if p.resolve() == zip_path.resolve():
            return False
        rel = p.relative_to(packet_root).as_posix()
        if rel == "00_INDEX/HASHES.sha256":
            return False
        return not rel.startswith("99_EXPORT/")

    files = [p for p in sorted(packet_root.rglob("*")) if should_include(p)]

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            rel = p.relative_to(packet_root).as_posix()
            arcname = f"{include_rel_prefix}/{rel}" if include_rel_prefix else rel
            info = zipfile.ZipInfo(arcname)
            info.date_time = fixed_dt
            info.compress_type = zipfile.ZIP_DEFLATED
            with p.open("rb") as f:
                zf.writestr(info, f.read())


def _maybe_write_pdf_cover(
    packet_root: Path,
    *,
    from_date: str,
    to_date: str,
    created_at_iso: str,
    ssot_root_display: str,
    run_count: int,
    message_count: int,
    artifact_count: int,
    version: str,
) -> Path | None:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas
    except Exception:
        return None

    pdf_path = (packet_root / "00_INDEX" / "COMPLIANCE_COVER.pdf").resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    w, h = A4

    left = 20 * mm
    top = h - 20 * mm

    c.setTitle(f"COMPLIANCE {from_date} {to_date}")
    c.setFont("Helvetica-Bold", 14)
    c.drawString(left, top, "Compliance Snapshot")

    c.setFont("Helvetica", 11)
    y = top - 10 * mm
    lines = [
        ("date_range", f"{from_date} … {to_date}"),
        ("created_at", created_at_iso),
        ("ssot_root", ssot_root_display),
        ("run_count", str(run_count)),
        ("message_count", str(message_count)),
        ("artifact_count", str(artifact_count)),
        ("version", version),
    ]
    for k, v in lines:
        c.drawString(left, y, f"{k}: {v}")
        y -= 6 * mm

    c.showPage()
    c.save()
    return pdf_path


def _parse_digest_message_and_artifact_counts(digest_md: Path) -> tuple[int, int, list[str]]:
    try:
        lines = digest_md.read_text(encoding="utf-8").splitlines()
    except Exception:
        return 0, 0, []

    message_count = sum(1 for ln in lines if ln.startswith("### "))

    artifact_paths: list[str] = []
    artifact_count = 0

    for ln in lines:
        # Example: "  - data/outbox/.../response.manifest.json  (sha256=...)"
        if "(sha256=" not in ln:
            continue
        stripped = ln.strip()
        if not stripped.startswith("-"):
            continue
        # Remove leading "-" and split by double space before "(sha256="
        try:
            left_part = stripped[1:].strip()
            path_part = left_part.split("(sha256=", 1)[0].strip()
            # The digest uses two spaces before (sha256=...). Be permissive.
            path_part = path_part.rstrip()
            if path_part:
                artifact_count += 1
                artifact_paths.append(path_part)
        except Exception:
            continue

    return message_count, artifact_count, artifact_paths


def _load_ssot_changes_from_digest_manifest(manifest_json: Path) -> list[dict[str, str]]:
    try:
        payload = json.loads(manifest_json.read_text(encoding="utf-8"))
    except Exception:
        return []

    ctx = payload.get("context")
    if not isinstance(ctx, dict):
        return []

    ch = ctx.get("ssot_changes")
    if not isinstance(ch, list):
        return []

    out: list[dict[str, str]] = []
    for item in ch:
        if not isinstance(item, dict):
            continue
        out.append({k: str(v) for k, v in item.items()})
    return out


@dataclass(frozen=True)
class CopyOp:
    src: Path
    dest_rel: str
    description: str


def _copy_file(packet_root: Path, op: CopyOp) -> Path:
    src = op.src.resolve()
    dest = (packet_root / op.dest_rel).resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


def _source_path_display(path: Path, *, repo_root: Path) -> str:
    debug = debug_paths_enabled()
    payload = redact_path_fields(path=path.resolve(), base=repo_root, debug=debug)
    # Prefer relative unless debug is enabled.
    if isinstance(payload, dict):
        return str(payload.get("path_abs") or payload.get("path") or payload.get("path_rel") or "")
    return ""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="compliance_snapshot",
        description="Compliance Snapshot exporter (offline, deterministic ordering)",
    )
    p.add_argument("--from", dest="from_date", required=True, help="Start date (YYYY-MM-DD)")
    p.add_argument("--to", dest="to_date", required=True, help="End date (YYYY-MM-DD)")
    p.add_argument("--ssot-root", default=None, help="SSOT root. Default: VO3LK3R_HOME")
    p.add_argument(
        "--out",
        default=None,
        help="Output base dir. Default: output/compliance/<from>_<to>/",
    )
    p.add_argument("--zip", action="store_true", help="Write deterministic zip into 99_EXPORT/")
    p.add_argument("--pdf", action="store_true", help="Write a minimal PDF cover sheet (ReportLab)")
    return p


def _project_root() -> Path:
    return settings.repo_root


def main() -> int:
    """Entry point with run context wrapper."""
    with run_context():
        return _main_impl()


def run_compliance_snapshot(
    *,
    from_date: str,
    to_date: str,
    ssot_root_str: str | None = None,
    out_dir_str: str | None = None,
    zip_enabled: bool = False,
    pdf_enabled: bool = False,
) -> int:
    """Run compliance snapshot with explicit arguments."""
    repo_root = _project_root()

    from_d = _parse_date(str(from_date))
    to_d = _parse_date(str(to_date))
    from_str = from_d.isoformat()
    to_str = to_d.isoformat()

    # Use ssot_root if provided, else try config, else try env var
    if ssot_root_str:
        ssot_root_str = str(ssot_root_str).strip()
    else:
        try:
            from src.config import get_settings

            ssot_root_str = str(get_settings().ssot_root)
        except Exception:
            # Fallback to environment variable
            ssot_root_str = str(os.environ.get("VO3LK3R_HOME") or "").strip()

    if not ssot_root_str:
        raise SystemExit("Missing --ssot-root, VO3LK3R_HOME, or SSOT_ROOT in config")

    ssot_root = _as_abs_under_repo(ssot_root_str, repo_root=repo_root)

    # Fehlerfall: Keine Daten vorhanden
    # Prüfe, ob mindestens ein CasePack/Indexdatei existiert, sonst abbrechen
    # Fehlerfall: Prüfe, ob in legal_cases.csv mindestens ein referenzierter CasePack eine index.json enthält
    register_path = None
    register_candidates = [
        ssot_root / "registers" / "legal_cases.csv",
        ssot_root / "legal_cases.csv",
    ]
    for candidate in register_candidates:
        if candidate.exists():
            register_path = candidate
            break

    found_index = False
    checked_paths = 0
    if register_path:
        with register_path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                raw_path = (row.get("path") or row.get("artifact_path") or "").strip()
                if not raw_path:
                    continue
                checked_paths += 1
                p = Path(raw_path)
                # Wenn absolut, direkt resolve, sonst relativ zum Projekt-Root
                if p.is_absolute():
                    case_path = p.resolve()
                else:
                    case_path = (repo_root / p).resolve()
                index_json = case_path / "00_INDEX" / "index.json"
                logger.info(f"[DEBUG] Prüfe CasePack: {case_path}")
                logger.info(f"[DEBUG] index.json existiert: {index_json.exists()} ({index_json})")
                if index_json.exists():
                    found_index = True
                    break
    if checked_paths > 0 and not found_index:
        logger.error("ERROR: No case data found (no index.json in any referenced CasePack)")
        return 1

    out_base = out_dir_str or f"output/compliance/{from_str}_{to_str}"
    out_base_abs = _as_abs_under_repo(str(out_base), repo_root=repo_root)

    packet_root = (out_base_abs / f"COMPLIANCE_{from_str}_{to_str}").resolve()

    idx_dir = (packet_root / "00_INDEX").resolve()
    act_dir = (packet_root / "01_ACTIVITY").resolve()
    ssot_dir = (packet_root / "02_SSOT").resolve()
    regs_dir = (ssot_dir / "registers_snapshot").resolve()
    schemas_dir = (ssot_dir / "schemas_snapshot").resolve()
    ev_dir = (packet_root / "03_EVIDENCE").resolve()
    export_dir = (packet_root / "99_EXPORT").resolve()

    for d in (idx_dir, act_dir, regs_dir, schemas_dir, ev_dir, export_dir):
        d.mkdir(parents=True, exist_ok=True)

    daily_root = (repo_root / "output" / "daily").resolve()

    copy_ops: list[CopyOp] = []
    source_map: dict[str, Path] = {}

    digest_dates: list[str] = []
    total_messages = 0
    total_artifacts_in_md = 0

    referenced_manifest_sources: dict[str, Path] = {}
    ssot_changes_all: list[dict[str, str]] = []

    # Parallel date processing (deterministic ordering maintained via result sorting)
    date_range = _date_range_inclusive(from_d, to_d)
    max_workers = min(4, os.cpu_count() or 1)  # Limit concurrency to avoid I/O contention

    def process_single_date(d: date_type) -> tuple[str, list[CopyOp], int, int, list[str], list[dict[str, str]]]:
        """Process single date's digest (thread-safe, deterministic)."""
        date_str = d.isoformat()
        digest_dir = (daily_root / date_str).resolve()
        digest_md = (digest_dir / "DAILY_DIGEST.md").resolve()

        local_copy_ops: list[CopyOp] = []
        local_ssot_changes: list[dict[str, str]] = []
        local_artifact_paths: list[str] = []

        if not digest_md.exists():
            return date_str, local_copy_ops, 0, 0, local_artifact_paths, local_ssot_changes

        mj = (digest_md.parent / f"{digest_md.stem}.manifest.json").resolve()
        ms = (digest_md.parent / f"{digest_md.stem}.manifest.sha256").resolve()

        dest_md = f"01_ACTIVITY/DAILY_DIGEST_{date_str}.md"
        local_copy_ops.append(CopyOp(src=digest_md, dest_rel=dest_md, description="daily_digest"))

        if mj.exists():
            dest_mj = f"01_ACTIVITY/DAILY_DIGEST_{date_str}.manifest.json"
            local_copy_ops.append(CopyOp(src=mj, dest_rel=dest_mj, description="daily_digest_manifest"))
            local_ssot_changes.extend(_load_ssot_changes_from_digest_manifest(mj))

        if ms.exists():
            dest_ms = f"01_ACTIVITY/DAILY_DIGEST_{date_str}.manifest.sha256"
            local_copy_ops.append(CopyOp(src=ms, dest_rel=dest_ms, description="daily_digest_manifest_sha"))

        msg_cnt, art_cnt, artifact_paths = _parse_digest_message_and_artifact_counts(digest_md)

        return date_str, local_copy_ops, msg_cnt, art_cnt, artifact_paths, local_ssot_changes

    # Execute parallel processing with deterministic ordering (Quick Win #2)
    if len(date_range) > 1 and max_workers > 1:
        # Use deterministic_map for order-preserving parallelization
        all_results = deterministic_map(fn=process_single_date, items=date_range, max_workers=max_workers)

        # Process results in date order (guaranteed by deterministic_map)
        for date_str, local_ops, msg_cnt, art_cnt, artifact_paths, local_changes in all_results:
            if local_ops:
                digest_dates.append(date_str)
                copy_ops.extend(local_ops)
                total_messages += msg_cnt
                total_artifacts_in_md += art_cnt
                ssot_changes_all.extend(local_changes)

                # Extract referenced manifests
                for p_str in artifact_paths:
                    if not (p_str.endswith(".manifest.json") or p_str.endswith(".manifest.sha256")):
                        continue
                    src = (
                        (repo_root / Path(p_str)).resolve() if not Path(p_str).is_absolute() else Path(p_str).resolve()
                    )
                    if not src.exists() or not src.is_file():
                        continue
                    rel_display = _relpath_for_display(src, repo_root=repo_root)
                    referenced_manifest_sources[rel_display] = src
    else:
        # Fallback: serial processing (for single-date or debugging)
        for d in date_range:
            date_str, local_ops, msg_cnt, art_cnt, artifact_paths, local_changes = process_single_date(d)

            if local_ops:
                digest_dates.append(date_str)
                copy_ops.extend(local_ops)
                total_messages += msg_cnt
                total_artifacts_in_md += art_cnt
                ssot_changes_all.extend(local_changes)

                for p_str in artifact_paths:
                    if not (p_str.endswith(".manifest.json") or p_str.endswith(".manifest.sha256")):
                        continue
                    src = (
                        (repo_root / Path(p_str)).resolve() if not Path(p_str).is_absolute() else Path(p_str).resolve()
                    )
                    if not src.exists() or not src.is_file():
                        continue
                    rel_display = _relpath_for_display(src, repo_root=repo_root)
                    referenced_manifest_sources[rel_display] = src

    # SSOT snapshots.
    registers_root = (ssot_root / "registers").resolve()
    schemas_root = (ssot_root / "schemas").resolve()

    if registers_root.exists() and registers_root.is_dir():
        for p in sorted(registers_root.glob("*.csv")):
            copy_ops.append(
                CopyOp(
                    src=p,
                    dest_rel=f"02_SSOT/registers_snapshot/{p.name}",
                    description="ssot_register",
                )
            )

    if schemas_root.exists() and schemas_root.is_dir():
        for p in sorted(schemas_root.glob("*.json")):
            copy_ops.append(
                CopyOp(
                    src=p,
                    dest_rel=f"02_SSOT/schemas_snapshot/{p.name}",
                    description="ssot_schema",
                )
            )

    # Evidence manifests referenced by digests.
    for rel_display in sorted(referenced_manifest_sources.keys()):
        src = referenced_manifest_sources[rel_display]
        safe = _safe_filename(rel_display.replace("/", "__"))
        copy_ops.append(
            CopyOp(
                src=src,
                dest_rel=f"03_EVIDENCE/{safe}",
                description="referenced_manifest",
            )
        )

    # Perform copies deterministically.
    for op in sorted(copy_ops, key=lambda x: (x.dest_rel, str(x.src).lower())):
        dest = _copy_file(packet_root, op)
        source_map[op.dest_rel] = op.src

    # Registry change summary by register file.
    by_register: dict[str, dict[str, int]] = {}
    for ch in ssot_changes_all:
        op = (ch.get("operation") or "").strip() or "(unknown)"
        target = (ch.get("target") or "").strip()
        register = Path(target).name if target else "(unknown)"
        by_register.setdefault(register, {})
        by_register[register][op] = by_register[register].get(op, 0) + 1

    registry_summary = [(k, by_register[k]) for k in sorted(by_register.keys())]

    created_at_iso = datetime.now().isoformat(timespec="seconds")

    ssot_root_display = _source_path_display(ssot_root, repo_root=repo_root)

    # Statepack reference (hash only, do not copy).
    statepack_ref: dict[str, str] | None = None
    exports_dir = (repo_root / "exports").resolve()
    if exports_dir.exists() and exports_dir.is_dir():
        statepacks = sorted(exports_dir.glob("VO3LK3R_STATEPACK_*.zip"))
        if statepacks:
            sp = statepacks[-1].resolve()
            statepack_ref = {
                "path": _relpath_for_display(sp, repo_root=repo_root),
                "sha256": sha256_file(sp) if sp.exists() else "",
            }

    run_count = len(digest_dates)

    index_md = _write_index_md(
        packet_root,
        from_date=from_str,
        to_date=to_str,
        created_at_iso=created_at_iso,
        ssot_root_display=ssot_root_display,
        run_count=run_count,
        message_count=total_messages,
        artifact_count=total_artifacts_in_md,
        registry_summary=registry_summary,
        statepack_ref=statepack_ref,
    )

    pdf_path: Path | None = None
    if bool(pdf_enabled):
        pdf_path = _maybe_write_pdf_cover(
            packet_root,
            from_date=from_str,
            to_date=to_str,
            created_at_iso=created_at_iso,
            ssot_root_display=ssot_root_display,
            run_count=run_count,
            message_count=total_messages,
            artifact_count=total_artifacts_in_md,
            version=__version__,
        )

    # Inventory for payload files (exclude 00_INDEX to avoid circular self-reporting).
    payload_hashes = _compute_hashes(packet_root, exclude_rel_prefixes=["00_INDEX/", "99_EXPORT/"])
    payload_rows: list[dict[str, str]] = []

    for rel, h in sorted(payload_hashes.items()):
        dest = (packet_root / rel).resolve()
        src = source_map.get(rel)
        src_disp = _source_path_display(src, repo_root=repo_root) if src else ""
        desc = "activity" if rel.startswith("01_ACTIVITY/") else ("ssot" if rel.startswith("02_SSOT/") else "evidence")
        payload_rows.append(
            {
                "dest_rel": rel,
                "bytes": str(dest.stat().st_size if dest.exists() else 0),
                "sha256": h,
                "source_path": src_disp,
                "description": desc,
            }
        )

    inv_path = _write_inventory_csv(packet_root, payload_rows)

    # Plan ZIP path early so manifest can reference it.
    zip_path = (export_dir / f"COMPLIANCE_{from_str}_{to_str}.zip").resolve()

    # compliance.manifest.json (explicit name)
    manifest_json = (idx_dir / "compliance.manifest.json").resolve()

    all_hashes_pre_manifest = _compute_hashes(packet_root)
    hashes_for_manifest = {
        k: v
        for k, v in all_hashes_pre_manifest.items()
        if k
        not in (
            "00_INDEX/compliance.manifest.json",
            "00_INDEX/HASHES.sha256",
        )
    }

    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "generated_at": created_at_iso,
        "range": {"from": from_str, "to": to_str},
        "inputs": {
            "daily_root": _relpath_for_display(daily_root, repo_root=repo_root),
            "ssot_root": ssot_root_display,
        },
        "outputs": {
            "packet_root": _relpath_for_display(packet_root, repo_root=repo_root),
            "index_md": "00_INDEX/COMPLIANCE_INDEX.md",
            "inventory_csv": "00_INDEX/FILE_INVENTORY.csv",
            "hashes_sha256": "00_INDEX/HASHES.sha256",
            "manifest_json": "00_INDEX/compliance.manifest.json",
            "manifest_sha256": "00_INDEX/compliance.manifest.sha256",
            "zip": "99_EXPORT/" + zip_path.name if bool(zip_enabled) else "",
            "pdf": "00_INDEX/COMPLIANCE_COVER.pdf" if pdf_path else "",
        },
        "totals": {
            "run_count": run_count,
            "message_count": total_messages,
            "artifact_count": total_artifacts_in_md,
        },
        "registry_changes": {
            "by_register": {k: by_register[k] for k in sorted(by_register.keys())},
        },
        "statepack": statepack_ref or {},
        "hashes": hashes_for_manifest,
    }

    manifest_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest_sha_path = (idx_dir / "compliance.manifest.sha256").resolve()
    manifest_sha_path.write_text(sha256_file(manifest_json) + "\n", encoding="utf-8")

    # Export zip (deterministic contents). ZIP excludes HASHES.sha256 to avoid circular hashing.
    if bool(zip_enabled):
        _make_zip_deterministic(zip_path, packet_root, include_rel_prefix=packet_root.name)

    # Final HASHES.sha256 (excludes itself; includes zip, index, inventory, manifest)
    final_hashes = _compute_hashes(packet_root)
    _write_hashes_sha256(packet_root, final_hashes)

    # Shared State Update
    state = SharedStateManager()
    state.set_sync("compliance.status", "success", agent_name="compliance")
    state.set_sync("compliance.timestamp", created_at_iso, agent_name="compliance")
    state.set_sync("compliance.output_dir", str(packet_root), agent_name="compliance")
    state.set_sync("compliance.message_count", total_messages, agent_name="compliance")
    state.set_sync("compliance.artifact_count", total_artifacts_in_md, agent_name="compliance")
    state.set_sync("compliance.zip_enabled", bool(zip_enabled), agent_name="compliance")

    state_path = packet_root / "shared_state.json"
    state.save_to_file(state_path)

    # Ensure deterministic permissions/paths in printed output (use relpaths).
    logger.info("COMPLIANCE SNAPSHOT: OK")
    logger.info("packet_root: %s", _relpath_for_display(packet_root, repo_root=repo_root))
    logger.info("index: %s", _relpath_for_display(index_md, repo_root=repo_root))
    logger.info("inventory: %s", _relpath_for_display(inv_path, repo_root=repo_root))
    logger.info("manifest: %s", _relpath_for_display(manifest_json, repo_root=repo_root))
    if bool(zip_enabled):
        logger.info("zip: %s", _relpath_for_display(zip_path, repo_root=repo_root))
    if pdf_path:
        logger.info("pdf: %s", _relpath_for_display(pdf_path, repo_root=repo_root))

    return 0


def _main_impl() -> int:
    args = build_parser().parse_args()
    return run_compliance_snapshot(
        from_date=args.from_date,
        to_date=args.to_date,
        ssot_root_str=str(args.ssot_root) if args.ssot_root else None,
        out_dir_str=args.out,
        zip_enabled=args.zip,
        pdf_enabled=args.pdf,
    )


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ConfigError as e:
        logger.error(f"Configuration error: {e.message}")
        raise SystemExit(e.exit_code) from e
    except MissingFileError as e:
        logger.error(f"Missing file: {e.message}")
        raise SystemExit(e.exit_code) from e
    except FileSystemError as e:
        logger.error(f"I/O error: {e.message}")
        raise SystemExit(e.exit_code) from e
