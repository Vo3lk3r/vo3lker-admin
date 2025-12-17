from __future__ import annotations

import argparse
import csv
import json
import shutil
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from .evidence import sha256_file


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
    if path.is_file():
        yield path
        return
    if path.is_dir():
        for p in sorted(path.rglob("*")):
            if p.is_file():
                yield p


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
    except Exception:
        return []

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


def _write_index_md(casepack_root: Path, case_id: str, case_row: dict[str, str], file_rows: list[dict[str, str]]) -> None:
    idx_path = (casepack_root / "00_INDEX" / "CASEPACK_INDEX.md").resolve()
    idx_path.parent.mkdir(parents=True, exist_ok=True)

    meta_lines = [
        f"# CASEPACK {case_id}\n",
        "\n",
        "## Case Metadata\n",
        f"- authority: {case_row.get('authority','').strip()}\n",
        f"- aktenzeichen: {case_row.get('aktenzeichen','').strip()}\n",
        f"- deadline: {case_row.get('deadline','').strip()}\n",
        f"- doc_type: {case_row.get('doc_type','').strip()}\n",
        f"- created_at: {case_row.get('created_at','').strip()}\n",
        "\n",
        "## Files\n",
    ]

    file_lines: list[str] = []
    for r in sorted(file_rows, key=lambda x: x.get("dest_rel", "")):
        file_lines.append(
            f"- {r.get('dest_rel','')} | {r.get('sha256','')} | {r.get('description','')} | {r.get('source_path','')}\n"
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
        if rel.startswith("99_EXPORT/"):
            return False
        return True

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
    root = _project_root()
    ssot_root = ssot_root.resolve()
    out_dir = out_dir.resolve()

    schema_path = (root / "01_SYSTEM" / "schemas" / "legal_cases.schema.json").resolve()
    required_cols = _load_schema_required(schema_path)

    registry_path = (ssot_root / "registers" / "legal_cases.csv").resolve()
    ensure_csv_has_columns(registry_path, required_cols, extra_columns=["extra_paths"])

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
                "description": "letter" if rel.startswith("01_LETTER/") else (
                    "evidence" if rel.startswith("03_EVIDENCE/") else "attachment"
                ),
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

    # Export zip (deterministic contents). NOTE: ZIP excludes HASHES.sha256 to avoid circular hashing.
    _make_zip_deterministic(export_zip, casepack_root, case_id, include_rel_prefix=case_id)

    # Final HASHES.sha256 (excludes itself; includes zip, index, inventory, manifest)
    final_hashes = _compute_hashes(casepack_root)
    _write_hashes_sha256(casepack_root, final_hashes)

    return CasePackResult(casepack_root=casepack_root, export_zip=export_zip, manifest_json=manifest_json)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m src.case_pack", description="Build deterministic LEGAL case packs")
    p.add_argument("--case-id", required=True)
    p.add_argument("--ssot-root", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--include-statepack", action="store_true")
    p.add_argument("--pdf", action="store_true")
    return p


def main() -> int:
    args = build_parser().parse_args()

    root = _project_root()
    ssot_root = _resolve_user_path(root, root, args.ssot_root)
    out_dir = _resolve_user_path(root, root, args.out)

    res = build_case_pack(
        case_id=args.case_id,
        ssot_root=ssot_root,
        out_dir=out_dir,
        include_statepack=bool(args.include_statepack),
        pdf=bool(args.pdf),
    )

    print("CASEPACK: OK")
    print("casepack_root:", res.casepack_root)
    print("export_zip:", res.export_zip)
    print("manifest:", res.manifest_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
