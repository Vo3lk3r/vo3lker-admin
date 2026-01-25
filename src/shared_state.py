"""
Shared State Manager - Inter-agent communication with versioning and notifications.

Provides:
- Thread-safe state mutations
- State versioning & rollback capability
- Change notifications / subscriptions
- Read/write isolation per agent
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from collections.abc import Callable
from contextlib import asynccontextmanager, contextmanager, suppress
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from src.logging_config import get_logger

try:
    from src.tracing import get_tracer

    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False


logger = get_logger(__name__)


@dataclass(frozen=True)
class StateVersion:
    """Versioned state snapshot."""

    version: int
    """Version number (incremented on each mutation)"""

    timestamp: str
    """ISO format timestamp"""

    agent_name: str
    """Name of agent that created this version"""

    change_summary: str
    """Summary of changes made"""

    state: dict[str, Any]
    """Complete state snapshot at this version"""


@asynccontextmanager
async def _async_file_lock(lock_path: Path, timeout_s: float = 5.0, poll_s: float = 0.05):
    """Async-friendly file lock for inter-process synchronization with stale lock detection."""
    start = time.monotonic()
    fd = None
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_RDWR)
            break
        except FileExistsError:
            # Stale lock detection
            try:
                content = lock_path.read_text(encoding="utf-8").strip()
                if content:
                    pid = int(content)
                    if not _is_pid_running(pid):
                        logger.warning(f"Detected stale lock file {lock_path} from PID {pid}. Removing.")
                        lock_path.unlink(missing_ok=True)
                        continue
            except (ValueError, OSError, ProcessLookupError):
                pass

            if time.monotonic() - start >= timeout_s:
                raise TimeoutError(f"Timed out acquiring lock {lock_path}") from None
            await asyncio.sleep(poll_s)
        except OSError as e:
            if not lock_path.parent.exists():
                lock_path.parent.mkdir(parents=True, exist_ok=True)
                continue
            raise e
    try:
        os.write(fd, str(os.getpid()).encode("utf-8"))
        yield
    finally:
        if fd is not None:
            with suppress(OSError):
                os.close(fd)
            with suppress(OSError):
                if lock_path.exists():
                    lock_path.unlink()


_shared_state_instance = None


def get_shared_state_manager(max_history: int = 100) -> SharedStateManager:
    """Factory function to retrieve the SharedStateManager singleton instance."""
    global _shared_state_instance
    if _shared_state_instance is None:
        _shared_state_instance = SharedStateManager(max_history=max_history)
    return _shared_state_instance


@contextmanager
def _file_lock(lock_path: Path, timeout_s: float = 5.0, poll_s: float = 0.05):
    """Simple file lock for inter-process synchronization with stale lock detection."""
    start = time.monotonic()
    fd = None
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_RDWR)
            break
        except FileExistsError:
            # Stale lock detection
            try:
                content = lock_path.read_text(encoding="utf-8").strip()
                if content:
                    pid = int(content)
                    if not _is_pid_running(pid):
                        logger.warning(f"Detected stale lock file {lock_path} from PID {pid}. Removing.")
                        lock_path.unlink(missing_ok=True)
                        continue
            except (ValueError, OSError, ProcessLookupError):
                pass

            if time.monotonic() - start >= timeout_s:
                raise TimeoutError(f"Timed out acquiring lock {lock_path}") from None
            time.sleep(poll_s)
        except OSError as e:
            if not lock_path.parent.exists():
                lock_path.parent.mkdir(parents=True, exist_ok=True)
                continue
            raise e
    try:
        os.write(fd, str(os.getpid()).encode("utf-8"))
        yield
    finally:
        if fd is not None:
            with suppress(OSError):
                os.close(fd)
            with suppress(OSError):
                if lock_path.exists():
                    lock_path.unlink()


def _is_pid_running(pid: int) -> bool:
    """Check if a process is still running (Windows/Linux compatible)."""
    if pid <= 0:
        return False
    try:
        if os.name == "nt":
            # Windows
            import ctypes

            process_query_information = 0x0400
            process_still_active = 259
            handle = ctypes.windll.kernel32.OpenProcess(process_query_information, False, pid)
            if not handle:
                return False
            exit_code = ctypes.c_ulong()
            ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code))
            ctypes.windll.kernel32.CloseHandle(handle)
            return exit_code.value == process_still_active
        else:
            # Unix
            os.kill(pid, 0)
            return True
    except (OSError, ProcessLookupError):
        return False
    except Exception:
        return False


class SharedStateManager:
    """
    Thread-safe shared state for inter-agent communication.

    Example:
        state = SharedStateManager()
        state.set("case_id", "TEST-001")
        state.set("compliance.manifests", {...})

        # Subscribe to changes
        state.subscribe("compliance.*", callback=on_compliance_change)

        # Get with defaults
        manifests = state.get("compliance.manifests", default=[])

        # Versioning
        state.rollback(to_version=3)
        history = state.get_history(limit=10)
    """

    def __init__(self, initial_state: dict[str, Any] | None = None, max_history: int = 100) -> None:
        """
        Initialize shared state.

        Args:
            initial_state: Optional initial state dict
            max_history: Maximum number of history entries to keep (prevents memory leaks)
        """
        self._state: dict[str, Any] = deepcopy(initial_state or {})
        self._lock = asyncio.Lock()
        self._version = 0
        self._max_history = max_history
        self._history: list[StateVersion] = []
        self._subscribers: dict[str, list[Callable]] = {}
        self.logger = logging.getLogger(f"{__name__}")
        if _tracing_available and _tracer:
            self.tracer = _tracer
        else:
            self.tracer = None

        # Record initial state in history
        if initial_state:
            self._history.append(
                StateVersion(
                    version=0,
                    timestamp=datetime.now().isoformat(),
                    agent_name="system",
                    change_summary="Initial state",
                    state=deepcopy(self._state),
                )
            )

    async def set(
        self,
        key: str,
        value: Any,
        agent_name: str = "unknown",
        change_summary: str = "",
    ) -> None:
        """
        Set a value in shared state (thread-safe).

        Args:
            key: Dot-notation key (e.g., "compliance.manifests")
            value: Value to set
            agent_name: Name of agent making this change
            change_summary: Optional summary of change

        Example:
            await state.set("case_id", "TEST-001", agent_name="autopilot")
            await state.set("compliance.status", "success", agent_name="compliance_agent")
        """
        async with self._lock:
            self._set_nested(self._state, key, value)
            self._version += 1

            # Record in history
            self._history.append(
                StateVersion(
                    version=self._version,
                    timestamp=datetime.now().isoformat(),
                    agent_name=agent_name,
                    change_summary=change_summary or f"Set {key}",
                    state=deepcopy(self._state),
                )
            )

            # Truncate history if needed
            if len(self._history) > self._max_history:
                self._history.pop(0)

            self.logger.debug(f"State updated: {key} (v{self._version}) by {agent_name}")

            # Notify subscribers
            await self._notify_subscribers(key, value, agent_name)

            if self.tracer:
                with self.tracer.start_as_current_span("state.set") as span:
                    span.set_attribute("key", key)
                    span.set_attribute("agent_name", agent_name)
                    span.set_attribute("version", self._version)

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a value from shared state (read-only, no locking needed).

        Args:
            key: Dot-notation key (e.g., "compliance.manifests")
            default: Default value if key not found

        Returns:
            Value at key, or default if not found
        """
        try:
            return self._get_nested(self._state, key)
        except (KeyError, TypeError):
            return default

    async def rollback(self, to_version: int) -> bool:
        """
        Rollback state to a previous version.

        Args:
            to_version: Version number to rollback to

        Returns:
            True if successful, False if version not found
        """
        async with self._lock:
            for version_entry in self._history:
                if version_entry.version == to_version:
                    self._state = deepcopy(version_entry.state)
                    self._version = to_version
                    self.logger.info(f"Rolled back to version {to_version}")
                    if self.tracer:
                        with self.tracer.start_as_current_span("state.rollback") as span:
                            span.set_attribute("to_version", to_version)
                    return True
            return False

    def get_history(self, limit: int = 10) -> list[StateVersion]:
        """
        Get state change history.

        Args:
            limit: Maximum number of entries to return

        Returns:
            List of StateVersion objects, most recent first
        """
        return list(reversed(self._history[-limit:]))

    def get_version(self) -> int:
        """Get current state version number."""
        return self._version

    def subscribe(
        self,
        key_pattern: str,
        callback: Callable[[str, Any, str], None],
    ) -> None:
        """
        Subscribe to state changes matching a pattern.

        Args:
            key_pattern: Glob pattern (e.g., "compliance.*", "*.status")
            callback: Function to call on matching changes (key, value, agent_name)

        Example:
            def on_compliance_change(key, value, agent_name):
                print(f"Compliance change: {key} = {value} (from {agent_name})")

            state.subscribe("compliance.*", callback=on_compliance_change)
        """
        if key_pattern not in self._subscribers:
            self._subscribers[key_pattern] = []
        self._subscribers[key_pattern].append(callback)
        self.logger.debug(f"Subscribed to pattern: {key_pattern}")

    async def _notify_subscribers(self, key: str, value: Any, agent_name: str) -> None:
        """Notify subscribers of state change."""
        import fnmatch

        for pattern, callbacks in self._subscribers.items():
            if fnmatch.fnmatch(key, pattern):
                for callback in callbacks:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            await callback(key, value, agent_name)
                        else:
                            callback(key, value, agent_name)
                    except Exception as e:
                        self.logger.error(f"Subscriber callback failed: {e}")

    def _get_nested(self, obj: Any, key: str) -> Any:
        """Get nested value using dot notation."""
        for part in key.split("."):
            obj = obj[part]
        return obj

    def _set_nested(self, obj: dict[str, Any], key: str, value: Any) -> None:
        """Set nested value using dot notation."""
        parts = key.split(".")
        for part in parts[:-1]:
            if part not in obj:
                obj[part] = {}
            obj = obj[part]
        obj[parts[-1]] = value

    def dump_state(self, output_path: Path | None = None) -> dict[str, Any]:
        """
        Dump current state to dict or file.

        Args:
            output_path: Optional file path to write JSON

        Returns:
            State dict
        """
        state_copy = deepcopy(self._state)

        if output_path:
            output_path.write_text(json.dumps(state_copy, indent=2, default=str), encoding="utf-8")
            self.logger.info(f"State dumped to {output_path}")

        return state_copy

    def set_sync(
        self,
        key: str,
        value: Any,
        agent_name: str = "unknown",
        change_summary: str = "",
    ) -> None:
        """Synchronous version of set (not thread-safe with async loop)."""
        self._set_nested(self._state, key, value)
        self._version += 1

        self._history.append(
            StateVersion(
                version=self._version,
                timestamp=datetime.now().isoformat(),
                agent_name=agent_name,
                change_summary=change_summary or f"Set {key}",
                state=deepcopy(self._state),
            )
        )
        # Truncate history if needed
        if len(self._history) > self._max_history:
            self._history.pop(0)
        self.logger.debug(f"State updated (sync): {key} (v{self._version}) by {agent_name}")

    async def load_from_file_async(self, path: Path) -> None:
        """Load state from JSON file asynchronously with file locking."""
        lock_path = path.with_suffix(path.suffix + ".lock")
        try:
            async with _async_file_lock(lock_path, timeout_s=5.0):
                if not await asyncio.to_thread(path.exists):
                    return
                content = await asyncio.to_thread(path.read_text, encoding="utf-8")
                data = json.loads(content)
                self._state = data
                self.logger.info(f"Loaded state from {path} (async)")
        except Exception as e:
            self.logger.error(f"Failed to load state from {path}: {e}")

    async def save_to_file_async(self, path: Path) -> None:
        """Save state to JSON file atomically with file locking."""
        lock_path = path.with_suffix(path.suffix + ".lock")
        temp_path = path.with_suffix(path.suffix + ".tmp")
        try:
            async with _async_file_lock(lock_path, timeout_s=5.0):
                await asyncio.to_thread(path.parent.mkdir, parents=True, exist_ok=True)
                content = json.dumps(self._state, indent=2, default=str)
                # Write to temp file first for atomicity
                await asyncio.to_thread(temp_path.write_text, content, encoding="utf-8")
                # Atomic rename (replace existing)
                if os.name == "nt":
                    # On Windows, os.replace can fail if the destination is open
                    # but we are under a file lock, so it should be safe.
                    await asyncio.to_thread(os.replace, str(temp_path), str(path))
                else:
                    await asyncio.to_thread(os.rename, str(temp_path), str(path))
                self.logger.info(f"Saved state to {path} (atomic async)")
        except Exception as e:
            self.logger.error(f"Failed to save state to {path}: {e}")
            if temp_path.exists():
                with suppress(OSError):
                    temp_path.unlink()

    def load_from_file(self, path: Path) -> None:
        """Load state from JSON file with file locking."""
        lock_path = path.with_suffix(path.suffix + ".lock")
        try:
            with _file_lock(lock_path, timeout_s=5.0):
                if not path.exists():
                    return
                data = json.loads(path.read_text(encoding="utf-8"))
                self._state = data
                self.logger.info(f"Loaded state from {path}")
        except Exception as e:
            self.logger.error(f"Failed to load state from {path}: {e}")

    def save_to_file(self, path: Path) -> None:
        """Save state to JSON file atomically with file locking."""
        lock_path = path.with_suffix(path.suffix + ".lock")
        temp_path = path.with_suffix(path.suffix + ".tmp")
        try:
            with _file_lock(lock_path, timeout_s=5.0):
                path.parent.mkdir(parents=True, exist_ok=True)
                content = json.dumps(self._state, indent=2, default=str)
                # Write to temp file first for atomicity
                temp_path.write_text(content, encoding="utf-8")
                # Atomic rename
                os.replace(str(temp_path), str(path))
                self.logger.info(f"Saved state to {path} (atomic)")
        except Exception as e:
            self.logger.error(f"Failed to save state to {path}: {e}")
            if temp_path.exists():
                with suppress(OSError):
                    temp_path.unlink()


__all__ = [
    "SharedStateManager",
    "StateVersion",
]
