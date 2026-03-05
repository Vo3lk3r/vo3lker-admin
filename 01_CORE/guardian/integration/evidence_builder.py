from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
GUARDIAN_LOG = ROOT / "01_CORE" / "guardian" / "logs" / "guardian.log"
VIOLATIONS_FILE = ROOT / "01_CORE" / "guardian" / "violations.json"
PREFLIGHT_REPORT = ROOT / "01_CORE" / "guardian" / "logs" / "preflight_report.json"
EVIDENCE_ROOT = ROOT / "04_OUTPUT" / "evidence_packs" / "GUARDIAN"


def _now_iso8601() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def _tail_lines(path: Path, limit: int) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]


def _safe_name(text: str) -> str:
    allowed = []
    for ch in text:
        if ch.isalnum() or ch in {"-", "_"}:
            allowed.append(ch)
        else:
            allowed.append("_")
    return "".join(allowed)[:64].strip("_") or "event"


def build_evidence_pack(decision_event: dict[str, Any]) -> dict[str, Any]:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    decision = str(decision_event.get("decision", "unknown")).lower()
    reason = _safe_name(str(decision_event.get("reason", "no_reason")))
    pack_dir = EVIDENCE_ROOT / f"{timestamp}_{decision}_{reason}"
    pack_dir.mkdir(parents=True, exist_ok=True)

    (pack_dir / "decision_event.json").write_text(
        json.dumps({"time": _now_iso8601(), "event": decision_event}, ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )
    (pack_dir / "guardian_log_excerpt.txt").write_text(
        "\n".join(_tail_lines(GUARDIAN_LOG, 200)) + "\n",
        encoding="utf-8",
    )

    violations = _read_json(VIOLATIONS_FILE, [])
    if not isinstance(violations, list):
        violations = []
    (pack_dir / "violations_excerpt.json").write_text(
        json.dumps(violations[-200:], ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )

    if PREFLIGHT_REPORT.exists():
        (pack_dir / "preflight_report.json").write_text(
            PREFLIGHT_REPORT.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    else:
        (pack_dir / "preflight_report.json").write_text(
            json.dumps({"status": "missing", "reason": "preflight_report_not_found"}, ensure_ascii=True, indent=2) + "\n",
            encoding="utf-8",
        )

    manifest_items = []
    for item in sorted(pack_dir.iterdir()):
        if item.is_file():
            manifest_items.append({"file": item.name, "sha256": _sha256(item), "size": item.stat().st_size})

    manifest = {
        "generated_at": _now_iso8601(),
        "pack_path": str(pack_dir),
        "decision": decision,
        "reason": reason,
        "files": manifest_items,
    }
    (pack_dir / "sha256_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=True, indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "ok": True,
        "pack_path": str(pack_dir),
        "manifest": str(pack_dir / "sha256_manifest.json"),
    }
