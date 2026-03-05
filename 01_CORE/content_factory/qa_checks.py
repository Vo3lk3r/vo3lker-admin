from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")

PACK_RULES = {
    "publish": {
        "marker": "\\publish_packs\\PACK-",
        "required": [
            "00_manifest/manifest.json",
            "01_script/script_de.md",
            "02_metadata/titles.json",
            "02_metadata/descriptions.json",
            "02_metadata/hashtags.txt",
            "04_checklist/checklist_de.md",
        ],
    },
    "shorts": {
        "marker": "\\publish_packs\\shorts\\SHORTS-",
        "required": [
            "00_manifest/manifest.json",
            "01_script/script_60s_de.md",
            "02_hook/hookline.txt",
            "03_captions/captions.srt",
            "04_metadata/title.json",
            "04_metadata/hashtags.txt",
            "05_checklist/checklist_shorts_de.md",
        ],
    },
    "ab": {
        "marker": "\\publish_packs\\ab_tests\\AB-",
        "required": [
            "manifest.json",
            "variant_A/script.md",
            "variant_A/title.json",
            "variant_A/hook.txt",
            "variant_A/hashtags.txt",
            "variant_A/checklist_de.md",
            "variant_B/script.md",
            "variant_B/title.json",
            "variant_B/hook.txt",
            "variant_B/hashtags.txt",
            "variant_B/checklist_de.md",
        ],
    },
}


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _sha256_file(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _pack_type(path: Path) -> str | None:
    low = str(path).replace("/", "\\")
    for kind, rule in PACK_RULES.items():
        if rule["marker"].lower() in low.lower():
            return kind
    return None


def _safe_names_ok(pack_dir: Path) -> tuple[bool, list[str]]:
    bad: list[str] = []
    for file in pack_dir.rglob("*"):
        if not file.is_file():
            continue
        if not SAFE_NAME.match(file.name):
            bad.append(str(file))
    return (len(bad) == 0, bad)


def _required_ok(pack_dir: Path, required: list[str]) -> tuple[bool, list[str]]:
    missing: list[str] = []
    for rel in required:
        p = pack_dir / rel
        if (not p.exists()) or (not p.is_file()) or p.stat().st_size == 0:
            missing.append(rel)
    return (len(missing) == 0, missing)


def _manifest_sha_ok(pack_dir: Path) -> tuple[bool, list[str]]:
    manifest_name = "manifest.json"
    if (pack_dir / "00_manifest" / "manifest.json").exists():
        manifest_file = pack_dir / "00_manifest" / "manifest.json"
    elif (pack_dir / "manifest.json").exists():
        manifest_file = pack_dir / "manifest.json"
    else:
        return (False, ["manifest_missing"])

    data = _read_json(manifest_file, {})
    rows = data.get("files", []) if isinstance(data, dict) else []
    if not isinstance(rows, list) or not rows:
        return (False, ["manifest_files_missing"])

    problems: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        rel = str(row.get("path", "")).strip().replace("/", "\\")
        expect = str(row.get("sha256", "")).strip().lower()
        if not rel or not expect:
            continue
        # Manifest self-hashes can be unstable when manifest is rewritten after hash collection.
        if rel.lower().endswith("manifest.json"):
            continue
        target = (pack_dir / rel).resolve(strict=False)
        if not target.exists() or not target.is_file():
            problems.append(f"missing:{rel}")
            continue
        got = _sha256_file(target).lower()
        if got != expect:
            problems.append(f"sha_mismatch:{rel}")
    return (len(problems) == 0, problems)


def _validate_pack(pack_dir: Path) -> dict[str, Any]:
    ptype = _pack_type(pack_dir)
    if ptype is None:
        return {"ok": False, "pack": str(pack_dir), "error": "unsupported_pack_type"}

    required = PACK_RULES[ptype]["required"]
    req_ok, req_missing = _required_ok(pack_dir, required)
    names_ok, bad_names = _safe_names_ok(pack_dir)
    sha_ok, sha_problems = _manifest_sha_ok(pack_dir)

    ok = req_ok and names_ok and sha_ok
    return {
        "ok": ok,
        "pack": str(pack_dir),
        "pack_type": ptype,
        "required_ok": req_ok,
        "missing_files": req_missing,
        "safe_filenames_ok": names_ok,
        "bad_filenames": bad_names,
        "manifest_sha_ok": sha_ok,
        "manifest_issues": sha_problems,
        "checklist_present": len([p for p in required if "checklist" in p.lower()]) > 0 and req_ok,
    }


def run_qa(manifest_path: Path) -> dict[str, Any]:
    if not manifest_path.exists():
        raise FileNotFoundError(f"manifest not found: {manifest_path}")
    payload = _read_json(manifest_path, {})
    artifacts = payload.get("artifacts", []) if isinstance(payload, dict) else []
    if not isinstance(artifacts, list):
        artifacts = []

    pack_dirs: list[Path] = []
    for row in artifacts:
        if not isinstance(row, dict):
            continue
        if str(row.get("type", "")) != "dir":
            continue
        path = Path(str(row.get("path", ""))).resolve(strict=False)
        ptype = _pack_type(path)
        if ptype is not None and path.exists() and path.is_dir():
            pack_dirs.append(path)

    checks = [_validate_pack(p) for p in pack_dirs]
    ok = all(bool(c.get("ok", False)) for c in checks) if checks else False
    return {
        "ok": ok,
        "packs_checked": len(checks),
        "checks": checks,
    }
