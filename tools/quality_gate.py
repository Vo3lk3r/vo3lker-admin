from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path


def _parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Quality gate checks.")
    p.add_argument("--out", default=None, help="Optional output directory for a JSON report.")
    p.add_argument("--strict", action="store_true", help="Fail on any check error or warning.")
    ns, _ = p.parse_known_args(argv)
    return ns


def _check_patches_size(repo_root: Path) -> tuple[bool, str]:
    patch_dir = repo_root / "patches"
    if not patch_dir.exists():
        return True, "patches/ not present"

    max_mb = int(os.getenv("VO3LK3R_PATCH_MAX_MB", "25"))
    total_bytes = 0
    for path in patch_dir.rglob("*"):
        if path.is_file():
            total_bytes += path.stat().st_size

    limit_bytes = max_mb * 1024 * 1024
    if total_bytes > limit_bytes:
        return False, f"patches/ size {total_bytes} exceeds {limit_bytes} bytes"

    return True, f"patches/ size OK ({total_bytes} bytes)"


def _check_absolute_links(repo_root: Path) -> tuple[bool, str]:
    roots = [
        repo_root / "docs",
        repo_root / "registers",
        repo_root / "policies",
        repo_root / "compliance",
        repo_root / "revenue",
        repo_root / "content",
    ]
    hits = []
    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() == ".json":
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if "file:///" in text:
                hits.append(str(path.relative_to(repo_root)))

    if hits:
        return False, f"Absolute file:/// links found: {', '.join(sorted(hits)[:10])}"
    return True, "No absolute file:/// links"


def _check_evidence_manifest(repo_root: Path) -> tuple[bool, str]:
    try:
        from scripts.validate_evidence import validate_evidence

        ok = validate_evidence()
        return ok, "Evidence manifest validation OK" if ok else "Evidence manifest validation failed"
    except Exception as exc:
        return False, f"Evidence validation error: {exc}"


def _check_requirements_lock(repo_root: Path) -> tuple[bool, str]:
    lock_path = repo_root / "requirements.lock"
    hash_path = repo_root / "requirements.lock.sha256"
    require_lock = os.getenv("VO3LK3R_REQUIRE_LOCK", "").lower() in ("1", "true", "yes")
    require_lock = require_lock or os.getenv("CI", "").lower() in ("1", "true", "yes")

    if not lock_path.exists():
        return (False, "requirements.lock missing") if require_lock else (True, "requirements.lock missing (optional)")

    digest = hashlib.sha256(lock_path.read_bytes()).hexdigest()
    if not hash_path.exists():
        return (False, "requirements.lock.sha256 missing") if require_lock else (True, "requirements.lock present")

    stored = hash_path.read_text(encoding="utf-8").strip().split()[0]
    if stored != digest:
        return False, "requirements.lock hash mismatch"
    return True, "requirements.lock hash OK"


def main(argv: list[str]) -> int:
    ns = _parse_args(argv)
    t0 = time.time()
    repo_root = Path(__file__).resolve().parent.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    checks = {
        "patches_size": _check_patches_size,
        "absolute_links": _check_absolute_links,
        "evidence_manifest": _check_evidence_manifest,
        "requirements_lock": _check_requirements_lock,
    }

    results: dict[str, dict[str, str | bool]] = {}
    failed = False

    for name, fn in checks.items():
        ok, detail = fn(repo_root)
        results[name] = {"ok": ok, "detail": detail}
        if not ok:
            failed = True

    status = "pass" if not failed else "fail"
    exit_code = 0 if status == "pass" or not ns.strict else 1

    report = {
        "tool": "quality_gate",
        "status": status,
        "exit_code": exit_code,
        "duration_s": round(time.time() - t0, 3),
        "checks": results,
    }

    if ns.out:
        out_dir = Path(ns.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "quality_gate_result.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Quality gate report written to {out_dir / 'quality_gate_result.json'}")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
