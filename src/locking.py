from __future__ import annotations

import logging
from pathlib import Path

try:
    from filelock import FileLock, Timeout
except ImportError:
    # Fallback for environments where filelock might not be installed (though it is in requirements.txt)
    FileLock = None  # type: ignore
    Timeout = None  # type: ignore

logger = logging.getLogger(__name__)


def get_content_queue_lock(ssot_root: Path, timeout: int = 10) -> FileLock | None:
    """Get a lock for the content queue to prevent concurrent read/write.

    Args:
        ssot_root: Path to the SSOT root directory
        timeout: Timeout in seconds to wait for lock

    Returns:
        FileLock instance or None if filelock is not available
    """
    if FileLock is None:
        logger.warning("filelock module not found. Concurrency safety is disabled.")
        return None

    lock_path = ssot_root / "registers" / "content_queue.csv.lock"
    return FileLock(str(lock_path), timeout=timeout)
