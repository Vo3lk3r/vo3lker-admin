from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "01_CORE" / "release" / "release_config.json"
OUTPUT_DIR = ROOT / "04_OUTPUT" / "releases"
LOG_FILE = ROOT / "01_CORE" / "monitoring" / "logs" / "release_pack.log"
GUARDIAN_POLICY = ROOT / "01_CORE" / "guardian" / "guardian_policy.json"
GUARDIAN_LOG = ROOT / "01_CORE" / "guardian" / "logs" / "guardian.log"
GUARDIAN_VIOLATIONS = ROOT / "01_CORE" / "guardian" / "violations.json"
AUDIT_JSONL = ROOT / "01_CORE" / "audits" / "audit_log.jsonl"
PROMPT_SNAPSHOT_ROOT = ROOT / "04_OUTPUT" / "prompts_snapshot"

SECRET_NAME_PATTERNS = (".env", "id_rsa", ".pem")
DEFAULT_PROTECTED = {"01_SYSTEM\\SECRETS", ".git", ".env", "id_rsa", "*.pem"}
MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso_now() -> str:
    return _now().isoformat()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _append_jsonl(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")


def _log(event: str, payload: dict[str, Any]) -> None:
    _append_jsonl(LOG_FILE, {"time": _iso_now(), "event": event, "payload": payload})


def _safe_rel(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("/", "\\")


def _git_commit() -> str:
    git_dir = ROOT / ".git"
    if not git_dir.exists():
        return "unavailable"
    proc = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return "unavailable"
    return proc.stdout.strip() or "unavailable"


def _env_summary() -> dict[str, Any]:
    return {
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "cwd": str(ROOT),
    }


def _load_protected_patterns() -> set[str]:
    policy = _read_json(GUARDIAN_POLICY, {})
    protected = set(DEFAULT_PROTECTED)
    if isinstance(policy, dict):
        paths = policy.get("protected_paths", [])
        if isinstance(paths, list):
            for item in paths:
                txt = str(item).strip()
                if txt:
                    protected.add(txt.replace("/", "\\"))
    return protected


def _is_secret_like(path: Path) -> bool:
    low = path.name.lower()
    if low == ".env" or low.startswith(".env."):
        return True
    if low == "id_rsa":
        return True
    if low.endswith(".pem"):
        return True
    return any(pat in low for pat in SECRET_NAME_PATTERNS)


def _matches_exclude(rel_path: str, excludes: list[str]) -> bool:
    normalized = rel_path.replace("/", "\\")
    for pattern in excludes:
        p = str(pattern).replace("/", "\\")
        if fnmatch.fnmatch(normalized, p) or fnmatch.fnmatch(normalized.lower(), p.lower()):
            return True
    return False


def _matches_protected(rel_path: str, protected_patterns: set[str]) -> bool:
    normalized = rel_path.replace("/", "\\")
    low = normalized.lower()
    for pattern in protected_patterns:
        p = pattern.replace("/", "\\").lower()
        if "*" in p:
            if fnmatch.fnmatch(low, p):
                return True
        else:
            if low == p or low.startswith(p + "\\"):
                return True
    return False


def _safe_collect_files(includes: list[str], excludes: list[str], protected_patterns: set[str]) -> list[Path]:
    files: list[Path] = []
    for inc in includes:
        base = (ROOT / Path(str(inc))).resolve(strict=False)
        if not base.exists():
            continue
        if base.is_file():
            rel = _safe_rel(base)
            if _matches_exclude(rel, excludes) or _matches_protected(rel, protected_patterns) or _is_secret_like(base):
                continue
            files.append(base)
            continue
        for candidate in base.rglob("*"):
            if not candidate.is_file():
                continue
            try:
                resolved = candidate.resolve(strict=True)
            except FileNotFoundError:
                continue
            try:
                resolved.relative_to(ROOT.resolve(strict=False))
            except ValueError:
                continue
            rel = _safe_rel(resolved)
            if _matches_exclude(rel, excludes):
                continue
            if _matches_protected(rel, protected_patterns):
                continue
            if _is_secret_like(resolved):
                continue
            if resolved.stat().st_size > MAX_FILE_SIZE_BYTES:
                continue
            files.append(resolved)
    unique: list[Path] = []
    seen: set[str] = set()
    for f in files:
        rel = _safe_rel(f).lower()
        if rel in seen:
            continue
        seen.add(rel)
        unique.append(f)
    return unique


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sanitize_violations(value: Any) -> Any:
    secret_keys = {"password", "secret", "token", "api_key", "key", "private_key"}
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for k, v in value.items():
            if str(k).lower() in secret_keys:
                out[str(k)] = "[REDACTED]"
            else:
                out[str(k)] = _sanitize_violations(v)
        return out
    if isinstance(value, list):
        return [_sanitize_violations(v) for v in value]
    return value


def _guardian_excerpt() -> dict[str, Any]:
    guardian_tail = []
    if GUARDIAN_LOG.exists():
        guardian_tail = GUARDIAN_LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-200:]

    violations = _read_json(GUARDIAN_VIOLATIONS, [])
    if not isinstance(violations, list):
        violations = []
    sanitized_violations = _sanitize_violations(violations[-50:])

    audit_rows: list[Any] = []
    if AUDIT_JSONL.exists():
        lines = AUDIT_JSONL.read_text(encoding="utf-8", errors="replace").splitlines()[-100:]
        for line in lines:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict):
                audit_rows.append(row)
    else:
        if GUARDIAN_LOG.exists():
            lines = GUARDIAN_LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-400:]
            for line in lines:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict) and str(row.get("kind", "")).lower() == "audit":
                    audit_rows.append(row)
        audit_rows = audit_rows[-50:]

    return {
        "created_at": _iso_now(),
        "guardian_log_tail_200": guardian_tail,
        "violations_sanitized_tail_50": sanitized_violations,
        "audit_entries_tail": audit_rows[-50:],
    }


def _latest_prompt_snapshot_dir() -> Path | None:
    if not PROMPT_SNAPSHOT_ROOT.exists() or not PROMPT_SNAPSHOT_ROOT.is_dir():
        return None
    candidates = [p for p in PROMPT_SNAPSHOT_ROOT.iterdir() if p.is_dir()]
    if not candidates:
        return None
    candidates.sort(key=lambda p: p.name, reverse=True)
    return candidates[0]


def build_release(config_path: Path) -> dict[str, Any]:
    config = _read_json(config_path, {})
    if not isinstance(config, dict):
        raise ValueError("Invalid release config")

    includes = config.get("include", [])
    excludes = config.get("exclude", [])
    if not isinstance(includes, list) or not isinstance(excludes, list):
        raise ValueError("release config include/exclude must be arrays")

    protected = _load_protected_patterns()
    files = _safe_collect_files([str(x) for x in includes], [str(x) for x in excludes], protected)
    latest_snapshot = _latest_prompt_snapshot_dir()
    if latest_snapshot is not None:
        snapshot_files = _safe_collect_files([_safe_rel(latest_snapshot)], [str(x) for x in excludes], protected)
        files.extend(snapshot_files)
    unique_files: list[Path] = []
    seen_rel: set[str] = set()
    for file in files:
        rel = _safe_rel(file).lower()
        if rel in seen_rel:
            continue
        seen_rel.add(rel)
        unique_files.append(file)
    files = unique_files

    timestamp = _now().strftime("%Y%m%d_%H%M")
    version = f"vo3lkr-{timestamp}"
    zip_path = OUTPUT_DIR / f"vo3lkr_release_{timestamp}.zip"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    manifest = {
        "version": version,
        "created_at": _iso_now(),
        "included_paths": [str(x) for x in includes]
        + ([str(_safe_rel(latest_snapshot))] if latest_snapshot is not None else []),
        "git_commit": _git_commit(),
        "env_summary": _env_summary(),
        "file_count": len(files),
    }
    sha_manifest: dict[str, str] = {}
    for file in files:
        rel = _safe_rel(file).replace("\\", "/")
        sha_manifest[rel] = _sha256_file(file)

    evidence = _guardian_excerpt()

    with ZipFile(zip_path, "w", compression=ZIP_DEFLATED) as archive:
        for file in files:
            rel = _safe_rel(file).replace("\\", "/")
            archive.write(file, arcname=rel)
        archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=True, indent=2) + "\n")
        archive.writestr("sha256_manifest.json", json.dumps(sha_manifest, ensure_ascii=True, indent=2) + "\n")
        archive.writestr("evidence_excerpt.json", json.dumps(evidence, ensure_ascii=True, indent=2) + "\n")

    result = {
        "ok": True,
        "zip_path": str(zip_path),
        "version": version,
        "file_count": len(files),
    }
    try:
        from latest_manager import update_latest

        latest_result = update_latest(OUTPUT_DIR)
        result["latest"] = latest_result
    except Exception as exc:
        latest_error = {"ok": False, "error": str(exc)}
        result["latest"] = latest_error
        _log("latest_release_update_failed", latest_error)
    _log("release_pack_created", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Build VO3LK3R release pack")
    parser.add_argument("--config", default=str(CONFIG_FILE))
    args = parser.parse_args()
    result = build_release(Path(args.config))
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
