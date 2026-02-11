"""
Run Context Management for Vo3lk3r.

Provides a thread-safe/async-safe context for tracking the current execution ID (run_id).
This is used to correlate logs and events across a single CLI execution or agent task.
"""

import contextvars
import csv
import os
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

# Global context variable for run_id
_run_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("run_id", default="unknown")

_RUN_ID_ENV_KEYS = ("VO3LK3R_RUN_ID", "VO3LKR_RUN_ID")
_AUDIT_HEADER = ["who", "what", "when", "why", "result", "evidence", "run_id"]


def generate_run_id() -> str:
    """Generate a new UUIDv4 run_id."""
    return str(uuid.uuid4())


def get_run_id() -> str:
    """Get the current run_id from context."""
    return _run_id_ctx.get()


def set_run_id(run_id: str) -> None:
    """Set the run_id for the current context."""
    _run_id_ctx.set(run_id)


def _get_env_run_id() -> str | None:
    for key in _RUN_ID_ENV_KEYS:
        value = os.environ.get(key)
        if value:
            return value
    return None


def _set_env_run_id(run_id: str) -> None:
    for key in _RUN_ID_ENV_KEYS:
        os.environ[key] = run_id


def _ensure_audit_log_header(audit_path: Path) -> None:
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    if not audit_path.exists():
        audit_path.write_text(",".join(_AUDIT_HEADER) + "\n", encoding="utf-8")
        return

    try:
        with audit_path.open("r", newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
    except OSError:
        return

    if not rows:
        audit_path.write_text(",".join(_AUDIT_HEADER) + "\n", encoding="utf-8")
        return

    header = rows[0]
    if header == _AUDIT_HEADER:
        return
    if "run_id" in header:
        return

    new_rows: list[list[str]] = [_AUDIT_HEADER]
    for row in rows[1:]:
        if not row:
            continue
        # Pad to header length, then append empty run_id
        while len(row) < len(header):
            row.append("")
        new_rows.append(row + [""])

    try:
        with audit_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(new_rows)
    except OSError:
        # Best-effort: audit log should not break execution
        return


def _append_run_id_audit(run_id: str) -> None:
    try:
        repo_root = Path(os.environ.get("VO3LK3R_REPO_ROOT", Path(__file__).resolve().parent.parent)).resolve()
        audit_path = repo_root / "registers" / "audit_log.csv"
        _ensure_audit_log_header(audit_path)
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with audit_path.open("a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "VO3LK3R",
                    "Run ID allocated",
                    timestamp,
                    "Run context initialization",
                    "SUCCESS",
                    "VO3LK3R_RUN_ID",
                    run_id,
                ]
            )
    except Exception:
        # Best-effort only; do not block execution on audit log failures.
        return


@contextmanager
def run_context(run_id: str | None = None) -> Generator[str, None, None]:
    """
    Context manager to set a run_id for a block of code.
    Restores the previous run_id upon exit.

    Args:
        run_id: Optional specific run_id. If None, checks current context,
               then VO3LK3R_RUN_ID/VO3LKR_RUN_ID env var, or generates a new one.

    Yields:
        The active run_id.
    """
    env = os.environ.get("VO3LK3R_ENV", "dev").lower()
    prev_env = {key: os.environ.get(key) for key in _RUN_ID_ENV_KEYS}
    if run_id is None:
        # 1. Check current context
        current = _run_id_ctx.get()
        if current and current != "unknown":
            run_id = current
        else:
            # 2. Check environment variable
            run_id = _get_env_run_id()
            # 3. Enforce run_id in production
            if not run_id and env == "prod":
                raise RuntimeError("VO3LK3R_RUN_ID is required in production.")
            # 4. Generate new in non-prod
            if not run_id:
                run_id = generate_run_id()
                _set_env_run_id(run_id)
                _append_run_id_audit(run_id)
            else:
                _set_env_run_id(run_id)
    else:
        _set_env_run_id(run_id)

    token = _run_id_ctx.set(run_id)
    try:
        yield run_id
    finally:
        _run_id_ctx.reset(token)
        for key, value in prev_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
