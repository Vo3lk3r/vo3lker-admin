from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile


def run(context: dict[str, Any]) -> dict[str, Any]:
    run_dir: Path = context["run_dir"]

    package_files = [
        "research.json",
        "script_de.md",
        "titles.json",
        "descriptions.json",
        "hashtags.txt",
    ]
    for name in package_files:
        if not (run_dir / name).exists():
            raise FileNotFoundError(f"Missing file for package: {name}")

    package_path = run_dir / "publish_ready_pack.zip"
    with ZipFile(package_path, mode="w", compression=ZIP_DEFLATED) as archive:
        for name in package_files:
            archive.write(run_dir / name, arcname=name)

    manifest = {
        "run_id": context["run_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "pipeline": "revenue_v1",
        "language": context["config"].get("language", "de"),
        "files": package_files + ["publish_ready_pack.zip"],
        "quality_checks": context["quality_checks"],
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "package_file": str(package_path), "manifest_file": str(run_dir / "manifest.json")}
