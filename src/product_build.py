from __future__ import annotations

import argparse
import csv
import json
import logging
import platform
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from .evidence import sha256_file

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProductRow:
    id: str
    created_at: str
    updated_at: str
    version: str
    price: str
    market: str
    status: str
    title: str
    source: str
    artifact_path: str

    slug: str | None = None
    description: str | None = None
    language: str | None = None
    category: str | None = None
    cover_image_path: str | None = None
    source_paths: str | None = None
    build_profile: str | None = None
    release_date: str | None = None
    changelog: str | None = None
    shopify_title: str | None = None
    shopify_tags: str | None = None
    digistore_title: str | None = None


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _resolve_under_root(root: Path, user_path: str) -> Path:
    # User-facing paths are relative to project root.
    return (root / user_path).resolve()


def _utc_now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def _timestamp_for_reports() -> str:
    return datetime.now().strftime("%Y-%m-%d_%H%M%S")


def _slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value or "product"


def _split_paths(value: str | None) -> list[str]:
    if not value:
        return []
    # Allow ';' or ',' separated lists.
    parts = re.split(r"[;,]", value)
    return [p.strip() for p in parts if p.strip()]


def ensure_csv_has_columns(csv_path: Path, required_prefix: list[str], optional: list[str]) -> None:
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")

    text = csv_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines:
        raise ValueError(f"CSV is empty: {csv_path}")

    header = next(csv.reader([lines[0]]))
    if header[: len(required_prefix)] != required_prefix:
        raise ValueError(
            "products.csv required header prefix mismatch. "
            f"Expected prefix={required_prefix} got={header[:len(required_prefix)]}"
        )

    missing = [c for c in optional if c not in header]
    if not missing:
        return

    new_header = header + missing
    out_lines: list[list[str]] = [new_header]

    if len(lines) > 1:
        for row in csv.reader(lines[1:]):
            row_extended = row + [""] * (len(new_header) - len(row))
            out_lines.append(row_extended)

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerows(out_lines)


def _read_products_row(products_csv: Path, product_id: str) -> ProductRow:
    with products_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("products.csv has no header")

        for row in reader:
            if (row.get("id") or "").strip() == product_id:
                def g(key: str) -> str:
                    return (row.get(key) or "").strip()

                return ProductRow(
                    id=g("id"),
                    created_at=g("created_at"),
                    updated_at=g("updated_at"),
                    version=g("version"),
                    price=g("price"),
                    market=g("market"),
                    status=g("status"),
                    title=g("title"),
                    source=g("source"),
                    artifact_path=g("artifact_path"),
                    slug=(row.get("slug") or "").strip() or None,
                    description=(row.get("description") or "").strip() or None,
                    language=(row.get("language") or "").strip() or None,
                    category=(row.get("category") or "").strip() or None,
                    cover_image_path=(row.get("cover_image_path") or "").strip() or None,
                    source_paths=(row.get("source_paths") or "").strip() or None,
                    build_profile=(row.get("build_profile") or "").strip() or None,
                    release_date=(row.get("release_date") or "").strip() or None,
                    changelog=(row.get("changelog") or "").strip() or None,
                    shopify_title=(row.get("shopify_title") or "").strip() or None,
                    shopify_tags=(row.get("shopify_tags") or "").strip() or None,
                    digistore_title=(row.get("digistore_title") or "").strip() or None,
                )

    raise KeyError(f"Product id not found: {product_id}")


def _copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())


def _iter_files(root: Path) -> Iterable[Path]:
    for p in sorted(root.rglob("*")):
        if p.is_file():
            yield p


def _write_hashes_sha256(bundle_root: Path, hashes_path: Path, extra_exclude_rel: set[str] | None = None) -> dict[str, str]:
    exclude = {hashes_path.relative_to(bundle_root).as_posix()}
    if extra_exclude_rel:
        exclude |= set(extra_exclude_rel)

    rel_to_hash: dict[str, str] = {}
    for f in _iter_files(bundle_root):
        rel = f.relative_to(bundle_root).as_posix()
        if rel in exclude:
            continue
        rel_to_hash[rel] = sha256_file(f)

    hashes_path.parent.mkdir(parents=True, exist_ok=True)
    with hashes_path.open("w", encoding="utf-8") as out:
        for rel in sorted(rel_to_hash.keys()):
            out.write(f"{rel_to_hash[rel]}  {rel}\n")

    return rel_to_hash


def _zip_deterministic(zip_path: Path, base_dir: Path, rel_paths: list[str]) -> None:
    import zipfile

    fixed_dt = (1980, 1, 1, 0, 0, 0)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(rel_paths):
            abs_path = (base_dir / rel).resolve()
            if not abs_path.exists() or not abs_path.is_file():
                continue
            info = zipfile.ZipInfo(filename=rel)
            info.date_time = fixed_dt
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, abs_path.read_bytes())


def _maybe_write_pdf(bundle_root: Path, product: ProductRow, pdf_path: Path, profile: str) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    width, height = A4

    y = height - 20 * mm
    x = 20 * mm
    leading = 6 * mm

    lines = [
        "PRODUCT EXPORT",
        "",
        f"id: {product.id}",
        f"title: {product.title}",
        f"version: {product.version}",
        f"profile: {profile}",
        f"market: {product.market}",
        f"status: {product.status}",
        f"price: {product.price}",
        f"generated_at: {_utc_now_iso()}",
    ]

    for line in lines:
        c.drawString(x, y, line)
        y -= leading
        if y < 20 * mm:
            c.showPage()
            y = height - 20 * mm

    c.save()


def _write_listing_md(path: Path, title: str, body_lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = [f"# {title}", ""] + body_lines + [""]
    path.write_text("\n".join(content), encoding="utf-8")


def _tool_versions() -> dict[str, str]:
    versions: dict[str, str] = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
    }
    try:
        import reportlab

        versions["reportlab"] = getattr(reportlab, "Version", "unknown")
    except Exception:
        versions["reportlab"] = "unavailable"
    return versions


def build_product_bundle(
    *,
    product_id: str,
    ssot_root: Path,
    out_dir: Path,
    profile: str,
    make_pdf: bool,
    make_zip: bool,
) -> Path:
    root = _project_root()

    ssot_root = ssot_root.resolve()
    out_dir = out_dir.resolve()

    products_csv = ssot_root / "registers" / "products.csv"

    required_prefix = [
        "id",
        "created_at",
        "updated_at",
        "version",
        "price",
        "market",
        "status",
        "title",
        "source",
        "artifact_path",
    ]
    optional_cols = [
        "slug",
        "description",
        "language",
        "category",
        "cover_image_path",
        "source_paths",
        "build_profile",
        "release_date",
        "changelog",
        "shopify_title",
        "shopify_tags",
        "digistore_title",
    ]
    ensure_csv_has_columns(products_csv, required_prefix, optional_cols)

    product = _read_products_row(products_csv, product_id)
    slug = product.slug or _slugify(product.title or product.id)

    bundle_root = (out_dir / "products" / product.id / product.version / profile).resolve()
    dirs = {
        "index": bundle_root / "00_INDEX",
        "assets": bundle_root / "01_ASSETS",
        "sources": bundle_root / "02_SOURCES",
        "pdf": bundle_root / "10_PDF",
        "export": bundle_root / "99_EXPORT",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)

    resolved_sources: list[dict[str, str]] = []

    for rel in _split_paths(product.source_paths):
        src = _resolve_under_root(root, rel)
        if not src.exists():
            raise FileNotFoundError(f"source_paths missing: {rel}")

        if src.is_dir():
            for f in sorted(src.rglob("*")):
                if not f.is_file():
                    continue
                rel_inside = f.relative_to(src).as_posix()
                dst_rel = Path(rel).as_posix().strip("/")
                dst = dirs["sources"] / dst_rel / rel_inside
                _copy_file(f, dst)
                resolved_sources.append(
                    {
                        "source": rel,
                        "resolved_abs": str(f.resolve()),
                        "bundle_rel": dst.relative_to(bundle_root).as_posix(),
                    }
                )
        else:
            dst = dirs["sources"] / Path(rel).name
            _copy_file(src, dst)
            resolved_sources.append(
                {
                    "source": rel,
                    "resolved_abs": str(src.resolve()),
                    "bundle_rel": dst.relative_to(bundle_root).as_posix(),
                }
            )

    if product.cover_image_path:
        cover_src = _resolve_under_root(root, product.cover_image_path)
        if not cover_src.exists() or not cover_src.is_file():
            raise FileNotFoundError(f"cover_image_path missing: {product.cover_image_path}")
        cover_dst = dirs["assets"] / Path(product.cover_image_path).name
        _copy_file(cover_src, cover_dst)

    shopify_md = dirs["index"] / "SHOPIFY_LISTING.md"
    digistore_md = dirs["index"] / "DIGISTORE24_LISTING.md"

    _write_listing_md(
        shopify_md,
        title=product.shopify_title or product.title,
        body_lines=[
            f"**Tags:** {product.shopify_tags or ''}",
            "",
            product.description or "",
            "",
            f"Version: {product.version}",
            f"Price: {product.price}",
        ],
    )
    _write_listing_md(
        digistore_md,
        title=product.digistore_title or product.title,
        body_lines=[
            product.description or "",
            "",
            f"Version: {product.version}",
            f"Price: {product.price}",
        ],
    )

    pdf_path = dirs["pdf"] / f"PRODUCT_{slug}_{product.version}_{profile}.pdf"
    if make_pdf:
        _maybe_write_pdf(bundle_root, product, pdf_path, profile)

    hashes_path = dirs["index"] / "HASHES.sha256"
    export_zip = dirs["export"] / f"PRODUCT_{slug}_{product.version}_{profile}_{_timestamp_for_reports()}.zip"

    zip_rel_excludes = {hashes_path.relative_to(bundle_root).as_posix()}
    if make_zip:
        # Include everything except the export folder and HASHES.sha256.
        rels_for_zip: list[str] = []
        for f in _iter_files(bundle_root):
            rel = f.relative_to(bundle_root).as_posix()
            if rel.startswith("99_EXPORT/"):
                continue
            if rel in zip_rel_excludes:
                continue
            rels_for_zip.append(rel)

        _zip_deterministic(export_zip, bundle_root, rels_for_zip)

    hashes_map = _write_hashes_sha256(bundle_root, hashes_path)

    manifest_path = dirs["index"] / "product.manifest.json"
    manifest: dict[str, Any] = {
        "schema": "vo3lkr.product.manifest.v1",
        "generated_at": _utc_now_iso(),
        "tool_versions": _tool_versions(),
        "inputs": {
            "ssot_root": str(ssot_root),
            "products_csv": str(products_csv),
            "product_id": product_id,
            "profile": profile,
            "pdf": bool(make_pdf),
            "zip": bool(make_zip),
        },
        "product_row": {
            "id": product.id,
            "created_at": product.created_at,
            "updated_at": product.updated_at,
            "version": product.version,
            "price": product.price,
            "market": product.market,
            "status": product.status,
            "title": product.title,
            "source": product.source,
            "artifact_path": product.artifact_path,
            "slug": product.slug,
            "description": product.description,
            "language": product.language,
            "category": product.category,
            "cover_image_path": product.cover_image_path,
            "source_paths": product.source_paths,
            "build_profile": product.build_profile,
            "release_date": product.release_date,
            "changelog": product.changelog,
            "shopify_title": product.shopify_title,
            "shopify_tags": product.shopify_tags,
            "digistore_title": product.digistore_title,
        },
        "resolved_sources": resolved_sources,
        "outputs": {
            "bundle_root": str(bundle_root),
            "hashes_sha256": hashes_path.relative_to(bundle_root).as_posix(),
            "product_manifest": manifest_path.relative_to(bundle_root).as_posix(),
            "export_zip": export_zip.relative_to(bundle_root).as_posix() if make_zip else None,
            "pdf": pdf_path.relative_to(bundle_root).as_posix() if make_pdf else None,
        },
        "sha256": {
            "files": hashes_map,
        },
    }

    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")

    # Recompute hashes to include the manifest itself.
    _write_hashes_sha256(bundle_root, hashes_path)

    return bundle_root


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="PRODUCT Export Pipeline (deterministic bundles)")
    p.add_argument("--product-id", required=True)
    p.add_argument("--ssot-root", default="01_SYSTEM")
    p.add_argument("--out", default="output")
    p.add_argument("--profile", default="normal", choices=["light", "normal", "max"])
    p.add_argument("--pdf", action="store_true")
    p.add_argument("--zip", action="store_true")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv or sys.argv[1:])
    root = _project_root()

    ssot_root = _resolve_under_root(root, args.ssot_root)
    out_dir = _resolve_under_root(root, args.out)

    build_product_bundle(
        product_id=args.product_id,
        ssot_root=ssot_root,
        out_dir=out_dir,
        profile=args.profile,
        make_pdf=bool(args.pdf),
        make_zip=bool(args.zip),
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
