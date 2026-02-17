import gzip
import hashlib
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

LOG_DIR = Path("logs") / "env_versions"
OBS_DIR = Path("logs") / "observability"
LOG_DIR.mkdir(parents=True, exist_ok=True)
OBS_DIR.mkdir(parents=True, exist_ok=True)

ENV_FILE = Path(".env")
SCHEMA_FILE = Path("config") / ".env.schema.yml"


def _flag(name: str, default: str = "0") -> bool:
    return os.getenv(name, default).strip() in ("1", "true", "TRUE", "yes", "YES", "on", "ON")


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _read_bytes(p: Path) -> bytes:
    try:
        return p.read_bytes()
    except Exception:
        return b""


def write_event(kind: str, payload: dict):
    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    out = OBS_DIR / f"{ts}__{kind}.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def snapshot():
    autopilot_off = _flag("AUTOPILOT_OFF", "0")
    panic = _flag("VO3LK3R_PANIC", "0") or _flag("PANIC_BUTTON", "0")
    omega = _flag("OMEGA_INTERLOCK", "0") or _flag("VO3LK3R_OMEGA_INTERLOCK", "0")

    if panic or omega:
        write_event(
            "env_drift_monitor_blocked",
            {
                "reason": "panic_or_omega",
                "AUTOPILOT_OFF": autopilot_off,
                "PANIC": panic,
                "OMEGA_INTERLOCK": omega,
            },
        )
        return

    env_bytes = _read_bytes(ENV_FILE)
    schema_bytes = _read_bytes(SCHEMA_FILE)

    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    record = {
        "ts": ts,
        "env_present": ENV_FILE.exists(),
        "schema_present": SCHEMA_FILE.exists(),
        "env_sha256": _sha256_bytes(env_bytes),
        "schema_sha256": _sha256_bytes(schema_bytes),
        "env_size": len(env_bytes),
        "schema_size": len(schema_bytes),
        "AUTOPILOT_OFF": autopilot_off,
    }

    out = LOG_DIR / f"{ts}__env_snapshot.json"
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
    write_event("env_snapshot_written", {"file": str(out), **record})

    rotate_days = int(os.getenv("VO3LK3R_LOG_ROTATE_DAYS", "14"))
    if rotate_days > 0 and not autopilot_off:
        rotate(older_than_days=rotate_days)


def rotate(older_than_days: int = 14):
    cutoff = datetime.utcnow() - timedelta(days=older_than_days)
    for p in LOG_DIR.glob("*.json"):
        try:
            ts = p.name.split("__", 1)[0]
            dt = datetime.strptime(ts, "%Y%m%dT%H%M%SZ")
        except Exception:
            continue
        if dt < cutoff:
            gz = p.with_suffix(p.suffix + ".gz")
            if gz.exists():
                try:
                    p.unlink()
                except Exception:
                    pass
                continue
            try:
                with gzip.open(gz, "wb") as f:
                    f.write(p.read_bytes())
                p.unlink()
                write_event("env_snapshot_rotated", {"from": str(p), "to": str(gz)})
            except Exception as e:
                write_event("env_snapshot_rotate_error", {"file": str(p), "error": str(e)})


if __name__ == "__main__":
    snapshot()
