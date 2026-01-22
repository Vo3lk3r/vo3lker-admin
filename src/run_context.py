"""
Run Context Management for Vo3lk3r.

Provides a thread-safe/async-safe context for tracking the current execution ID (run_id).
This is used to correlate logs and events across a single CLI execution or agent task.
"""

import contextvars
import os
import uuid
from collections.abc import Generator
from contextlib import contextmanager

# Global context variable for run_id
_run_id_ctx: contextvars.ContextVar[str] = contextvars.ContextVar("run_id", default="unknown")


def generate_run_id() -> str:
    """Generate a new UUIDv4 run_id."""
    return str(uuid.uuid4())


def get_run_id() -> str:
    """Get the current run_id from context."""
    return _run_id_ctx.get()


def set_run_id(run_id: str) -> None:
    """Set the run_id for the current context."""
    _run_id_ctx.set(run_id)


@contextmanager
def run_context(run_id: str | None = None) -> Generator[str, None, None]:
    """
    Context manager to set a run_id for a block of code.
    Restores the previous run_id upon exit.

    Args:
        run_id: Optional specific run_id. If None, checks current context,
               then VO3LKR_RUN_ID env var, or generates a new one.

    Yields:
        The active run_id.
    """
    if run_id is None:
        # 1. Check current context
        current = _run_id_ctx.get()
        if current and current != "unknown":
            run_id = current
        else:
            # 2. Check environment variable
            run_id = os.environ.get("VO3LKR_RUN_ID")
            # 3. Generate new
            if not run_id:
                run_id = generate_run_id()

    token = _run_id_ctx.set(run_id)
    try:
        yield run_id
    finally:
        _run_id_ctx.reset(token)
