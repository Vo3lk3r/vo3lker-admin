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
import fnmatch
import hashlib
import json
import os
import threading
import time
from collections.abc import Callable
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

try:
    _WATCHDOG_AVAILABLE = True
except ImportError:
    _WATCHDOG_AVAILABLE = False

from dependency_injector.wiring import Provide, inject

from src.config import get_settings
from src.governance.black_box import get_black_box
from src.governance.resource_scaler import get_resource_scaler
from src.logging_config import get_logger

try:
    from src.tracing import get_tracer

    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False


logger = get_logger(__name__)

_GLOBAL_STATE: SharedStateManager | None = None
_shared_state_instance: SharedStateManager | None = None


@runtime_checkable
class StateBackend(Protocol):
    """Protocol for state backends (supports both sync and async access)."""

    def get(self, key: str, default: Any = None) -> Any: ...
    async def set(self, key: str, value: Any) -> None: ...
    async def set_many(self, updates: dict[str, Any]) -> None: ...
    def keys(self) -> list[str]: ...
    def clear(self) -> None: ...
    def dump(self) -> dict[str, Any]: ...
    async def load(self) -> None: ...
    async def save(self) -> None: ...
    async def close(self) -> None: ...
    async def patch(self, key: str, partial_value: dict[str, Any]) -> None: ...
    async def publish(self, channel: str, message: Any) -> None: ...

    on_change_callback: Callable[[str, Any], None] | None = None


class InMemoryBackend:
    """Default in-memory backend with file persistence."""

    def __init__(self, initial_state: dict[str, Any] | None = None, state_file: Path | None = None) -> None:
        self._state: dict[str, Any] = deepcopy(initial_state or {})
        self._lock = threading.Lock()
        self._state_file = state_file
        self.logger = get_logger(f"{__name__}.InMemoryBackend")
        self._save_task: asyncio.Task | None = None
        self._needs_save = False
        self.on_change_callback: Callable[[str, Any], None] | None = None
        self._last_mtime = 0.0
        self._observer = None

        if self._state_file and _WATCHDOG_AVAILABLE:
            self._start_watcher()

    def _start_watcher(self) -> None:
        """Phase 146: Starts a file watcher for cross-process synchronization."""
        if not self._state_file:
            return

        try:
            from watchdog.events import FileSystemEventHandler
            from watchdog.observers import Observer

            class StateFileHandler(FileSystemEventHandler):
                def __init__(self, backend):
                    self.backend = backend

                def on_modified(self, event):
                    if not event.is_directory and Path(event.src_path).resolve() == self.backend._state_file.resolve():
                        self.backend._handle_file_change()

            self._observer = Observer()
            # Watch the parent directory
            self._observer.schedule(StateFileHandler(self), str(self._state_file.parent), recursive=False)
            self._observer.start()
            self.logger.info(f"PHASE 146: File watcher started for {self._state_file}")

            # Record initial mtime
            if self._state_file.exists():
                self._last_mtime = self._state_file.stat().st_mtime
        except Exception as e:
            self.logger.warning(f"PHASE 146: Failed to start file watcher: {e}")

    def _handle_file_change(self) -> None:
        """Callback for file watcher to reload state if changed by another process."""
        if not self._state_file or not self._state_file.exists():
            return

        try:
            current_mtime = self._state_file.stat().st_mtime
            if current_mtime > self._last_mtime:
                self.logger.debug(f"PHASE 146: External state change detected on {self._state_file.name}")
                # We reload in a separate thread or just load_sync if we are in a background thread already
                self.load_sync()
                self._last_mtime = current_mtime
        except Exception as e:
            self.logger.error(f"PHASE 146: Error handling file change: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        try:
            obj = self._state
            for part in key.split("."):
                obj = obj[part]
            return obj
        except (KeyError, TypeError):
            return default

    async def set(self, key: str, value: Any) -> None:
        await self.set_many({key: value})

    def set_sync(self, key: str, value: Any) -> None:
        """Synchronous version of set (Phase 111)."""
        self.set_many_sync({key: value})

    async def set_many(self, updates: dict[str, Any]) -> None:
        self.set_many_sync(updates)

    async def patch(self, key: str, partial_value: dict[str, Any]) -> None:
        """Phase 160: Partial dictionary update (Differential)."""
        with self._lock:
            current = self.get(key, {})
            if isinstance(current, dict) and isinstance(partial_value, dict):
                current.update(partial_value)
                self.set_many_sync({key: current})
            else:
                self.set_many_sync({key: partial_value})

    async def publish(self, channel: str, message: Any) -> None:
        """Phase 050: Publishes a message to a channel (simulated for InMemory)."""
        self.logger.debug(f"PHASE 050: InMemory publish to {channel}: {message}")
        # In memory, we could implement a simple callback mechanism if needed,
        # but for now, we just log it as it's primarily for Redis.
        pass

    def set_many_sync(self, updates: dict[str, Any]) -> None:
        """Synchronous version of set_many (Phase 111)."""
        with self._lock:
            for key, value in updates.items():
                obj = self._state
                parts = key.split(".")
                for part in parts[:-1]:
                    if part not in obj:
                        obj[part] = {}
                    obj = obj[part]
                obj[parts[-1]] = value

            if self._state_file:
                # Trigger background save
                self._trigger_background_save()

    def _trigger_background_save(self) -> None:
        """Triggers a background save loop if not already running."""
        self._needs_save = True

        if self._save_task is None or self._save_task.done():
            try:
                loop = asyncio.get_running_loop()
                # PHASE 111: Check if loop is running and not closing
                if loop.is_running():
                    self._save_task = loop.create_task(self._background_save_loop())
            except (RuntimeError, AttributeError):
                # No running loop or loop doesn't support create_task (e.g. during shutdown)
                # It will be saved next time an async operation occurs or when closed.
                self.logger.debug("Background save not scheduled: no running event loop.")

    async def _background_save_loop(self) -> None:
        """Loop that handles pending saves with debouncing."""
        try:
            while self._needs_save:
                # Wait for debounce
                await asyncio.sleep(0.1)

                # If we were cancelled during sleep, we exit here
                # Clear flag before saving so that if a set() happens during save,
                # we know we need another pass.
                self._needs_save = False
                await self.save()
        except asyncio.CancelledError:
            # We don't set self._needs_save = False here,
            # so close() will see it and perform the final save.
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error in background save loop: {e}")
        finally:
            self._save_task = None

    def keys(self) -> list[str]:
        return list(self._state.keys())

    def clear(self) -> None:
        self._state.clear()
        if self._state_file:
            self._trigger_background_save()

    def dump(self) -> dict[str, Any]:
        return deepcopy(self._state)

    def load_sync(self) -> None:
        """Synchronous version of load (Phase 111)."""
        if not self._state_file or not self._state_file.exists():
            return
        try:
            content = self._state_file.read_text(encoding="utf-8")

            # PHASE 145: Attempt quantum decryption if encryption is enabled
            settings = get_settings()
            new_state = {}
            if settings.state_encryption_enabled:
                from src.security.quantum_resilience import get_quantum_manager

                try:
                    quantum_manager = get_quantum_manager()
                    new_state = quantum_manager.decrypt_data(content)
                    self.logger.info("PHASE 145: Encrypted state loaded successfully (sync).")
                except Exception as e:
                    self.logger.warning(
                        f"PHASE 145: Failed to decrypt state file (sync), attempting JSON fallback: {e}"
                    )
                    new_state = json.loads(content)
            else:
                # Fallback to standard JSON
                new_state = json.loads(content)

            with self._lock:
                old_state = self._state
                self._state = new_state
                self._last_mtime = self._state_file.stat().st_mtime

            # PHASE 146: Notify subscribers of all changes
            if self.on_change_callback:
                self._notify_all_changes(old_state, new_state)

        except json.JSONDecodeError:
            self.logger.error(f"Failed to decode state file (sync) {self._state_file}: Invalid JSON")
        except Exception as e:
            self.logger.error(f"Failed to load state file (sync) {self._state_file}: {e}")

    def _notify_all_changes(self, old_state: dict[str, Any], new_state: dict[str, Any], prefix: str = "") -> None:
        """Phase 146: Recursively compares old and new state to trigger callbacks."""
        if not self.on_change_callback:
            return

        for key, value in new_state.items():
            full_key = f"{prefix}.{key}" if prefix else key
            old_value = old_state.get(key)

            if isinstance(value, dict) and isinstance(old_value, dict):
                self._notify_all_changes(old_value, value, full_key)
            elif value != old_value:
                try:
                    res = self.on_change_callback(full_key, value)
                    if asyncio.iscoroutine(res):
                        # We are likely in a background thread (watchdog).
                        # Try to find a loop to run this coroutine.
                        try:
                            loop = asyncio.get_running_loop()
                            if loop.is_running():
                                loop.create_task(res)
                            else:
                                asyncio.run(res)
                        except RuntimeError:
                            # No loop in this thread. Use a one-off run or schedule if we have a global loop.
                            try:
                                # One-off run for background thread sync
                                asyncio.run(res)
                            except Exception as e:
                                self.logger.warning(f"Failed to run async callback in sync context: {e}")
                except Exception as e:
                    self.logger.error(f"Error in change callback for {full_key}: {e}")

    async def load(self) -> None:
        if not self._state_file or not self._state_file.exists():
            return
        try:
            content = await asyncio.to_thread(self._state_file.read_text, encoding="utf-8")

            # PHASE 145: Attempt quantum decryption if encryption is enabled
            settings = get_settings()
            if settings.state_encryption_enabled:
                from src.security.quantum_resilience import get_quantum_manager

                try:
                    quantum_manager = get_quantum_manager()
                    self._state = quantum_manager.decrypt_data(content)
                    self.logger.info("PHASE 145: Encrypted state loaded successfully.")
                    return
                except Exception as e:
                    self.logger.warning(f"PHASE 145: Failed to decrypt state file, attempting JSON fallback: {e}")

            self._state = json.loads(content)
        except Exception as e:
            self.logger.error(f"Failed to load state: {e}")

    async def save(self) -> None:
        if not self._state_file:
            return
        lock_path = self._state_file.with_suffix(self._state_file.suffix + ".lock")
        temp_path = self._state_file.with_suffix(self._state_file.suffix + ".tmp")
        try:
            # Phase 115+: Increased timeout for high parallel load
            async with _async_file_lock(lock_path, timeout_s=45.0):
                await asyncio.to_thread(self._state_file.parent.mkdir, parents=True, exist_ok=True)

                settings = get_settings()
                if settings.state_encryption_enabled:
                    from src.security.quantum_resilience import get_quantum_manager

                    quantum_manager = get_quantum_manager()
                    content = quantum_manager.encrypt_data(self._state)
                    self.logger.debug("PHASE 145: State encrypted for persistence.")
                else:
                    content = json.dumps(self._state, indent=2, default=str)

                # Phase 115+: Integrity Check (Write-then-Verify)
                expected_hash = hashlib.sha256(content.encode()).hexdigest()
                await asyncio.to_thread(temp_path.write_text, content, encoding="utf-8")

                written_content = await asyncio.to_thread(temp_path.read_text, encoding="utf-8")
                actual_hash = hashlib.sha256(written_content.encode()).hexdigest()

                if expected_hash != actual_hash:
                    raise OSError(
                        f"Integrity failure during save! Hash mismatch: expected {expected_hash}, got {actual_hash}"
                    )

                if os.name == "nt":
                    # Phase 104+: Robust Windows file swap
                    try:
                        await asyncio.to_thread(os.replace, str(temp_path), str(self._state_file))
                    except OSError:
                        await asyncio.to_thread(os.remove, str(self._state_file))
                        await asyncio.to_thread(os.rename, str(temp_path), str(self._state_file))
                else:
                    await asyncio.to_thread(os.replace, str(temp_path), str(self._state_file))
        except Exception as e:
            self.logger.error(f"Failed to save state: {e}")
        finally:
            # PHASE 146: Improved cleanup with existence check and error handling
            try:
                if await asyncio.to_thread(temp_path.exists):
                    await asyncio.to_thread(temp_path.unlink, missing_ok=True)
            except Exception as e:
                self.logger.warning(f"Failed to cleanup temp file {temp_path}: {e}")

    async def close(self) -> None:
        """Closes the backend and waits for pending saves."""
        if self._save_task and not self._save_task.done():
            self._save_task.cancel()
            try:
                await asyncio.wait_for(self._save_task, timeout=1.0)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                self.logger.debug("Background save task cancelled during close.")
            except RuntimeError as e:
                # PHASE 111: Handle cases where the event loop is already closed during teardown
                if "Event loop is closed" in str(e):
                    self.logger.warning("Event loop closed before background save task could be joined.")
                else:
                    raise
            except Exception as e:
                self.logger.error(f"Error during close: {e}")

        # Final save after task is gone
        if self._needs_save:
            try:
                await self.save()
            except RuntimeError as e:
                if "Event loop is closed" in str(e):
                    self.logger.warning("Event loop closed during final state save.")
                else:
                    raise
            except Exception as e:
                self.logger.error(f"Final save failed: {e}")

        self._save_task = None
        self.logger.info("InMemoryBackend closed.")


@dataclass(frozen=True)
class StateVersion:
    """Versioned state snapshot (Phase 180: Compressed)."""

    version: int
    """Version number (incremented on each mutation)"""

    timestamp: str
    """ISO format timestamp"""

    agent_name: str
    """Name of agent that created this version"""

    change_summary: str
    """Summary of changes made"""

    data: bytes
    """Compressed state snapshot (zlib + json)"""

    @property
    def state(self) -> dict[str, Any]:
        """Decompresses and returns the state dictionary."""
        import zlib

        try:
            # PHASE 145: Attempt decryption if data starts with a potential encrypted header
            data_to_decompress = self.data
            try:
                from src.security.quantum_resilience import QuantumResilienceManager

                qr_manager = QuantumResilienceManager()
                # If it doesn't start with zlib header, it might be encrypted (base64)
                if not self.data.startswith(b"x\x9c"):
                    try:
                        decrypted = qr_manager.decrypt_bytes(self.data.decode("utf-8"))
                        if decrypted:
                            data_to_decompress = decrypted
                    except Exception:
                        # Fallback for cognitive resilience: it might be raw uncompressed JSON or corrupted
                        pass
            except ImportError:
                pass

            decompressed = zlib.decompress(data_to_decompress)
            return json.loads(decompressed.decode("utf-8"))
        except Exception:
            # Fallback for old uncompressed data if migration failed
            try:
                return json.loads(self.data.decode("utf-8"))
            except Exception:
                return {}

    @classmethod
    def create(cls, version: int, agent_name: str, change_summary: str, state: dict[str, Any]) -> StateVersion:
        """Creates a new compressed and potentially encrypted state version."""
        import zlib

        serialized = json.dumps(state).encode("utf-8")
        compressed = zlib.compress(serialized)

        final_data = compressed
        # PHASE 145: Quantum-Resilient Encryption
        try:
            settings = get_settings()
            if settings.state_encryption_enabled:
                from src.security.quantum_resilience import QuantumResilienceManager

                qr_manager = QuantumResilienceManager()
                encrypted = qr_manager.encrypt_bytes(compressed)
                if encrypted:
                    final_data = encrypted.encode("utf-8")
        except Exception as e:
            logger.warning(f"PHASE 145: Quantum encryption failed, falling back to compression only: {e}")

        return cls(
            version=version,
            timestamp=datetime.now().isoformat(),
            agent_name=agent_name,
            change_summary=change_summary,
            data=final_data,
        )


@dataclass(frozen=True)
class StateCheckpoint:
    """
    Phase 115: Semantic Checkpoint.
    A named marker in the state history for easy rollback.
    """

    label: str
    version: int
    timestamp: str
    metadata: dict[str, Any]
    agent_name: str


class AsyncFileLock:
    """Async-friendly file lock for inter-process synchronization with stale lock detection."""

    def __init__(self, lock_path: Path, timeout_s: float = 40.0, poll_s: float = 0.1):
        self.lock_path = lock_path
        self.timeout_s = timeout_s
        self.poll_s = poll_s
        self.fd = None

    async def __aenter__(self):  # noqa: C901
        import random

        start = time.monotonic()
        while True:
            try:
                self.fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_RDWR)
                break
            except FileExistsError:
                # Stale lock detection
                try:
                    mtime = self.lock_path.stat().st_mtime
                    age = time.time() - mtime

                    content = self.lock_path.read_text(encoding="utf-8").strip()
                    if content:
                        pid = int(content)
                        if not _is_pid_running(pid):
                            logger.warning(f"Detected stale lock file {self.lock_path} from PID {pid}. Removing.")
                            self.lock_path.unlink(missing_ok=True)
                            continue
                    elif age > 5.0:
                        logger.warning(f"Detected empty stale lock file {self.lock_path} (age: {age:.1f}s). Removing.")
                        self.lock_path.unlink(missing_ok=True)
                        continue
                except (ValueError, OSError, ProcessLookupError):
                    logger.debug(f"Stale lock detection skipped for {self.lock_path}")

                if time.monotonic() - start >= self.timeout_s:
                    raise TimeoutError(f"Timed out acquiring lock {self.lock_path} after {self.timeout_s}s") from None

                jitter = random.uniform(0.5, 1.5)
                await asyncio.sleep(self.poll_s * jitter)
            except OSError as e:
                if not self.lock_path.parent.exists():
                    self.lock_path.parent.mkdir(parents=True, exist_ok=True)
                    continue
                raise e

        try:
            pid_str = str(os.getpid())
            os.write(self.fd, pid_str.encode("utf-8"))
        except Exception as e:
            if self.fd is not None:
                os.close(self.fd)
                self.fd = None
            raise e
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.fd is not None:
            try:
                os.close(self.fd)
            except OSError as e:
                logger.warning(f"Error closing lock fd: {e}")
            self.fd = None

        try:
            # Phase 111: Use to_thread for blocking file operations in async context
            exists = await asyncio.to_thread(self.lock_path.exists)
            if exists:
                content = await asyncio.to_thread(self.lock_path.read_text, encoding="utf-8")
                if content.strip() == str(os.getpid()):
                    await asyncio.to_thread(self.lock_path.unlink, missing_ok=True)
        except Exception as e:
            logger.warning(f"Error removing lock file {self.lock_path}: {e}")


def _async_file_lock(lock_path: Path, timeout_s: float = 40.0, poll_s: float = 0.1):
    """Factory for AsyncFileLock (compatibility shim)."""
    return AsyncFileLock(lock_path, timeout_s, poll_s)


_shared_state_instance = None


def get_shared_state_manager(
    max_history: int = 100, initial_state: dict[str, Any] | None = None, swarm_id: str | None = None
) -> SharedStateManager:
    """Factory function to retrieve the SharedStateManager singleton instance (Phase 111)."""
    global _shared_state_instance
    if _shared_state_instance is None:
        settings = get_settings()
        backend = None

        # Phase 118: Support for multiple backends via settings or environment
        backend_type = os.environ.get("VO3LK3R_STATE_BACKEND", settings.state_backend).lower()

        if backend_type == "redis":
            backend = RedisBackend(redis_url=settings.redis_url, swarm_id=swarm_id)
        elif backend_type == "sql":
            # Default to local sqlite for the swarm
            db_path = Path(settings.repo_root) / "data" / f"state_{swarm_id or 'default'}.db"
            backend = SQLBackend(db_url=f"sqlite+aiosqlite:///{db_path}")

        _shared_state_instance = SharedStateManager(
            max_history=max_history, backend=backend, initial_state=initial_state
        )
    return _shared_state_instance


def reset_shared_state_singleton():
    """Reset the singleton instance (for testing)."""
    global _shared_state_instance
    if _shared_state_instance:
        # Phase 111: Attempt to close the backend if we are in an async loop
        try:
            loop = asyncio.get_running_loop()
            if loop.is_running():
                # We can't await here because this is a sync function,
                # but we can schedule the close task.
                loop.create_task(_shared_state_instance.close())
        except (RuntimeError, AttributeError):
            logger.debug("Shared state close not scheduled: no running event loop.")
    _shared_state_instance = None


@contextmanager
def _file_lock(lock_path: Path, timeout_s: float = 20.0, poll_s: float = 0.1):  # noqa: C901
    """Simple file lock for inter-process synchronization with stale lock detection."""
    import random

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
                logger.debug(f"Stale sync lock detection skipped for {lock_path}")

            if time.monotonic() - start >= timeout_s:
                raise TimeoutError(f"Timed out acquiring lock {lock_path} after {timeout_s}s") from None

            # Phase 104+: Randomized jitter to prevent thundering herd
            jitter = random.uniform(0.5, 1.5)
            time.sleep(poll_s * jitter)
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
            try:
                os.close(fd)
            except OSError as e:
                logger.warning(f"Error closing sync lock fd: {e}")

            try:
                if lock_path.exists():
                    lock_path.unlink()
            except OSError as e:
                logger.warning(f"Error removing sync lock file {lock_path}: {e}")


def _is_pid_running(pid: int) -> bool:
    """Check if a process is still running (Windows/Linux compatible)."""
    # PHASE 130: MagicMock safety for tests
    if hasattr(pid, "__getattr__") and "MagicMock" in str(type(pid)):
        return True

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


class RedisBackend:
    """Redis-based state backend for distributed environments."""

    def __init__(self, redis_url: str = "redis://localhost:6379", swarm_id: str | None = None) -> None:
        self.redis_url = redis_url
        self.logger = get_logger(f"{__name__}.RedisBackend")
        self._cache: dict[str, Any] = {}
        self._redis: Any = None
        self._pubsub: Any = None
        self._pool: Any = None

        # Phase 104+: Multi-swarm namespacing
        self.swarm_id = swarm_id or os.environ.get("VO3LK3R_SWARM_ID", "default")
        self._key_prefix = f"vo3lkr:swarm:{self.swarm_id}:state"

        # Phase 117: Adaptive capacity
        self.max_connections = 20
        self._pubsub_task: asyncio.Task | None = None
        self.on_change_callback: Callable[[str, Any], None] | None = None

    async def _ensure_redis(self):
        if self._redis is not None:
            return True

        import redis.asyncio as redis
        from redis.asyncio.connection import ConnectionPool

        self.logger.info(f"Connecting to Redis at {self.redis_url} (max_connections={self.max_connections})")
        try:
            # Phase 111: Production-ready connection settings
            self._pool = ConnectionPool.from_url(
                self.redis_url,
                decode_responses=True,
                max_connections=self.max_connections,
                socket_timeout=5.0,
                socket_connect_timeout=5.0,
                retry_on_timeout=True,
            )
            self._redis = redis.Redis(connection_pool=self._pool)
            self._pubsub = self._redis.pubsub()

            # Verify connection
            await self._redis.ping()

            # Phase 104+: Start background listener for remote updates
            if self._pubsub_task is None or self._pubsub_task.done():
                self._pubsub_task = asyncio.create_task(self._listen_for_updates())

            self.logger.info("Redis connection established.")
        except Exception as e:
            self.logger.error(f"Failed to connect to Redis: {e}")
            self._redis = None
            self._pubsub = None
            # Phase 111: Fallback to local-only if Redis is unreachable
            self.logger.warning("Redis unreachable. Operating in LOCAL-ONLY mode.")
            return False
        return True

    async def check_health(self) -> bool:
        """Checks if Redis is reachable and namespace is accessible."""
        try:
            connected = await self._ensure_redis()
            if not connected:
                return False
            await self._redis.ping()
            # Verify namespace write access
            test_key = f"{self._key_prefix}:health_check"
            await self._redis.set(test_key, "ok", ex=5)
            return True
        except Exception as e:
            self.logger.error(f"Redis health check failed: {e}")
            return False

    async def get_swarm_metrics(self) -> dict[str, Any]:
        """Phase 104+: Retrieve metrics for the current swarm namespace."""
        connected = await self._ensure_redis()
        if not connected or not self._redis:
            return {"status": "disconnected"}

        try:
            pattern = f"{self._key_prefix}:*"
            keys = await self._redis.keys(pattern)

            # Count keys excluding updates channel
            data_keys = [k for k in keys if not k.endswith(":updates")]

            # Estimate memory usage (optional/expensive, so we just return count for now)
            return {
                "status": "connected",
                "swarm_id": self.swarm_id,
                "key_count": len(data_keys),
                "prefix": self._key_prefix,
            }
        except Exception as e:
            self.logger.error(f"Failed to get swarm metrics: {e}")
            return {"status": "error", "error": str(e)}

    async def update_capacity(self, new_max_connections: int):
        """Phase 117: Dynamically update connection pool capacity."""
        if new_max_connections == self.max_connections:
            return

        self.logger.info(f"PHASE 117: Updating Redis capacity: {self.max_connections} -> {new_max_connections}")
        self.max_connections = new_max_connections

        if self._redis:
            # Reconnect with new pool size
            await self.close()
            await self._ensure_redis()

    async def close(self):
        """Closes the Redis connection and cancels background tasks."""
        if self._pubsub_task:
            self._pubsub_task.cancel()
            try:
                # Give it a tiny bit of time to cancel
                await asyncio.wait_for(self._pubsub_task, timeout=0.5)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                self.logger.debug("Redis pubsub task cancelled during close.")
            except Exception as e:
                self.logger.error(f"Error cancelling pubsub task: {e}")

        if self._pubsub:
            try:
                await self._pubsub.unsubscribe()
                await self._pubsub.close()
            except Exception as e:
                self.logger.error(f"Error closing pubsub: {e}")

        if self._redis:
            try:
                await self._redis.close()
            except Exception as e:
                self.logger.error(f"Error closing redis: {e}")
            self._redis = None
            self._pubsub = None
            self._pubsub_task = None
            self.logger.info("Redis connection closed.")

    async def _listen_for_updates(self):  # noqa: C901
        """Listens for remote updates via Redis Pub/Sub and invalidates/updates local cache."""
        channel = f"{self._key_prefix}:updates"
        await self._pubsub.subscribe(channel)
        self.logger.info(f"Subscribed to Redis updates on {channel}")

        settings = get_settings()
        quantum_manager = None
        if settings.state_encryption_enabled:
            from src.security.quantum_resilience import get_quantum_manager

            quantum_manager = get_quantum_manager()

        try:
            async for message in self._pubsub.listen():
                if message["type"] == "message":
                    raw_data = message["data"]
                    if raw_data is None:
                        continue

                    # PHASE 145: Attempt quantum decryption if enabled
                    try:
                        if quantum_manager:
                            data = quantum_manager.decrypt_data(raw_data)
                        else:
                            data = json.loads(raw_data)
                    except Exception:
                        # Fallback for non-encrypted legacy messages if any
                        try:
                            data = json.loads(raw_data) if raw_data else None
                        except Exception as e:
                            self.logger.error(f"Failed to decode Redis update: {e}")
                            continue

                    if not data or not isinstance(data, dict) or "key" not in data or "value" not in data:
                        continue

                    key = data["key"]
                    value = data["value"]

                    # Update local cache
                    self._update_local_cache(key, value)

                    # Notify SharedStateManager if callback registered
                    if self.on_change_callback:
                        try:
                            res = self.on_change_callback(key, value)
                            if asyncio.iscoroutine(res):
                                asyncio.create_task(res)
                        except Exception as cb_err:
                            self.logger.error(f"Callback error in Redis updates: {cb_err}")
        except asyncio.CancelledError:
            self.logger.info("Redis Pub/Sub listener cancelled.")
        except GeneratorExit:
            # Phase 111: Handle generator exit to avoid aclose() RuntimeError
            self.logger.debug("Redis Pub/Sub generator exiting.")
        except Exception as e:
            self.logger.error(f"Redis Pub/Sub error: {e}")

    def _update_local_cache(self, key: str, value: Any):
        """Helper to update the nested local cache dictionary."""
        parts = key.split(".")
        obj = self._cache
        for part in parts[:-1]:
            if part not in obj:
                obj[part] = {}
            obj = obj[part]
        obj[parts[-1]] = value

    def get(self, key: str, default: Any = None) -> Any:
        try:
            obj = self._cache
            for part in key.split("."):
                obj = obj[part]
            return obj
        except (KeyError, TypeError):
            return default

    def clear(self) -> None:
        """
        Clears local cache and schedules remote clear if redis is available.
        Note: This is a synchronous call but might trigger async tasks.
        """
        self._cache.clear()
        if self._redis:
            # We use create_task to clear Redis asynchronously
            async def _clear_redis():
                keys = await self._redis.keys(f"{self._key_prefix}:*")
                if keys:
                    await self._redis.delete(*keys)

            asyncio.create_task(_clear_redis())

    async def set(self, key: str, value: Any) -> None:
        await self.set_many({key: value})

    async def set_many(self, updates: dict[str, Any]) -> None:
        connected = await self._ensure_redis()

        # Update local cache immediately (optimistic)
        for key, value in updates.items():
            self._update_local_cache(key, value)

        if not connected or not self._redis:
            return

        settings = get_settings()
        quantum_manager = None
        if settings.state_encryption_enabled:
            from src.security.quantum_resilience import get_quantum_manager

            quantum_manager = get_quantum_manager()

        try:
            # PHASE 146: Pipeline for high-throughput updates
            pipeline = self._redis.pipeline()
            channel = f"{self._key_prefix}:updates"

            for key, value in updates.items():
                redis_key = f"{self._key_prefix}:{key}"

                if quantum_manager:
                    # Encrypt value before storing
                    payload = quantum_manager.encrypt_data(value)
                    update_payload = quantum_manager.encrypt_data({"key": key, "value": value})
                else:
                    payload = json.dumps(value)
                    update_payload = json.dumps({"key": key, "value": value})

                pipeline.set(redis_key, payload)
                pipeline.publish(channel, update_payload)

            await pipeline.execute()

        except Exception as e:
            self.logger.error(f"Failed to persist batch to Redis: {e}")
            self._redis = None  # Force reconnect

    async def patch(self, key: str, partial_value: dict[str, Any]) -> None:
        """Phase 160: Differential update for Redis using optimistic locking or merge."""
        connected = await self._ensure_redis()
        if not connected or not self._redis:
            # Fallback to local cache update if Redis is down
            self._update_local_cache(key, partial_value)
            return

        # Optimization: For dictionaries, we can fetch, merge, and set.
        current = self.get(key, {})
        if isinstance(current, dict) and isinstance(partial_value, dict):
            current.update(partial_value)
            await self.set(key, current)
        else:
            await self.set(key, partial_value)

    async def publish(self, channel: str, message: Any) -> None:
        """Phase 050: Publishes a message to a Redis channel."""
        connected = await self._ensure_redis()
        if not connected or not self._redis:
            self.logger.warning(f"PHASE 050: Redis not connected. Cannot publish to {channel}.")
            return

        settings = get_settings()
        quantum_manager = None
        if settings.state_encryption_enabled:
            from src.security.quantum_resilience import get_quantum_manager

            quantum_manager = get_quantum_manager()

        try:
            if quantum_manager:
                payload = quantum_manager.encrypt_data(message)
            else:
                payload = json.dumps(message)

            await self._redis.publish(channel, payload)
            self.logger.debug(f"PHASE 050: Message published to Redis channel: {channel}")
        except Exception as e:
            self.logger.error(f"PHASE 050: Failed to publish message to Redis: {e}")
            self._redis = None  # Force reconnect

    def keys(self) -> list[str]:
        """Returns all keys in the current swarm namespace (without prefix)."""
        return list(self._cache.keys())

    def dump(self) -> dict[str, Any]:
        """Returns a copy of the local cache (fully namespaced state)."""
        return deepcopy(self._cache)

    async def load(self) -> None:  # noqa: C901
        """Loads all state from Redis into local cache."""
        await self._ensure_redis()
        pattern = f"{self._key_prefix}:*"
        keys = await self._redis.keys(pattern)
        self.logger.debug(f"Found {len(keys)} keys in Redis with pattern {pattern}")

        new_state = {}
        settings = get_settings()
        quantum_manager = None
        if settings.state_encryption_enabled:
            from src.security.quantum_resilience import get_quantum_manager

            quantum_manager = get_quantum_manager()

        for rk in keys:
            if rk.endswith(":updates"):
                continue  # Skip channel
            # Strip prefix
            key = rk[len(self._key_prefix) + 1 :]
            val_raw = await self._redis.get(rk)
            try:
                self.logger.debug(f"Loading key {rk}, val_raw type: {type(val_raw)}, value: {val_raw}")
                if val_raw is not None:
                    # PHASE 145: Decrypt if enabled
                    if quantum_manager:
                        try:
                            val = quantum_manager.decrypt_data(val_raw)
                        except Exception as e:
                            self.logger.debug(f"Decryption failed for {rk}, falling back to JSON: {e}")
                            # Fallback for unencrypted data
                            val = json.loads(val_raw) if val_raw else None
                    else:
                        val = json.loads(val_raw) if val_raw else None

                    if val is None:
                        continue

                    # Nest into new_state
                    parts = key.split(".")
                    obj = new_state
                    for part in parts[:-1]:
                        if part not in obj:
                            obj[part] = {}
                        obj = obj[part]
                    obj[parts[-1]] = val
            except Exception as e:
                self.logger.error(f"Error processing Redis key {rk}: {e}")
                continue

        self._cache = new_state
        self.logger.info(f"Loaded {len(keys)} keys from Redis.")

    async def save(self) -> None:
        # With Redis, set() already persists.
        self.logger.debug("Redis backend save() is a no-op.")


class SQLBackend:
    """
    PHASE 118: SQL-based state backend (Aiosqlite implementation).
    Provides structured, relational state storage with async support.
    """

    def __init__(self, db_url: str = "sqlite+aiosqlite:///state.db") -> None:
        self.db_url = db_url
        self.logger = get_logger(f"{__name__}.SQLBackend")
        self.on_change_callback: Callable[[str, Any], None] | None = None
        self._engine = None
        self._session_factory = None
        self._cache: dict[str, Any] = {}

    async def _ensure_db(self):
        """Initializes SQLAlchemy engine and tables."""
        if self._engine is not None:
            return True

        try:
            import datetime

            from sqlalchemy import Column, DateTime, String, Text
            from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
            from sqlalchemy.orm import declarative_base, sessionmaker

            self._engine = create_async_engine(self.db_url)
            self._session_factory = sessionmaker(self._engine, expire_on_commit=False, class_=AsyncSession)

            Base = declarative_base()

            class StateEntry(Base):
                __tablename__ = "shared_state"
                key = Column(String, primary_key=True)
                value = Column(Text)
                updated_at = Column(DateTime, default=datetime.datetime.utcnow)

            async with self._engine.begin() as conn:
                # SQLite-specific durability/performance tuning for frequent writes.
                if self.db_url.startswith("sqlite"):
                    await conn.exec_driver_sql("PRAGMA journal_mode=WAL")
                    await conn.exec_driver_sql("PRAGMA synchronous=NORMAL")
                await conn.run_sync(Base.metadata.create_all)

            self.StateEntry = StateEntry
            return True
        except ImportError:
            self.logger.error("SQLAlchemy or aiosqlite not installed. SQLBackend disabled.")
            return False
        except Exception as e:
            self.logger.error(f"Failed to initialize SQLBackend: {e}")
            return False

    async def get(self, key: str, default: Any = None) -> Any:
        """Retrieves a value from SQL backend with local caching."""
        if key in self._cache:
            return self._cache[key]

        if not await self._ensure_db():
            return default

        from sqlalchemy import select

        async with self._session_factory() as session:
            result = await session.execute(select(self.StateEntry).filter_by(key=key))
            entry = result.scalar_one_or_none()
            if entry:
                try:
                    val = json.loads(entry.value)
                    self._cache[key] = val
                    return val
                except json.JSONDecodeError:
                    return entry.value
            return default

    async def set(self, key: str, value: Any) -> None:
        """Persists a value to SQL backend and updates local cache."""
        self._cache[key] = value

        if not await self._ensure_db():
            return

        import datetime

        from sqlalchemy import select

        async with self._session_factory() as session:
            async with session.begin():
                result = await session.execute(select(self.StateEntry).filter_by(key=key))
                entry = result.scalar_one_or_none()

                val_str = json.dumps(value, default=str)

                if entry:
                    entry.value = val_str
                    entry.updated_at = datetime.datetime.utcnow()
                else:
                    new_entry = self.StateEntry(key=key, value=val_str)
                    session.add(new_entry)

        if self.on_change_callback:
            res = self.on_change_callback(key, value)
            if asyncio.iscoroutine(res):
                await res

    async def set_many(self, updates: dict[str, Any]) -> None:  # noqa: C901
        """Atomic batch update for SQL backend."""
        if not updates:
            return

        # Keep cache in sync regardless of DB availability.
        self._cache.update(updates)

        if not await self._ensure_db():
            if self.on_change_callback:
                for key, value in updates.items():
                    res = self.on_change_callback(key, value)
                    if asyncio.iscoroutine(res):
                        await res
            return

        now = datetime.datetime.utcnow()
        rows = [
            {"key": key, "value": json.dumps(value, default=str), "updated_at": now} for key, value in updates.items()
        ]

        # SQLite fast-path: single UPSERT statement for all rows.
        if self.db_url.startswith("sqlite"):
            from sqlalchemy.dialects.sqlite import insert as sqlite_insert

            async with self._session_factory() as session:
                async with session.begin():
                    stmt = sqlite_insert(self.StateEntry).values(rows)
                    stmt = stmt.on_conflict_do_update(
                        index_elements=["key"],
                        set_={"value": stmt.excluded.value, "updated_at": now},
                    )
                    await session.execute(stmt)
        else:
            # Generic fallback for non-SQLite backends.
            for key, value in updates.items():
                await self.set(key, value)
            return

        if self.on_change_callback:
            for key, value in updates.items():
                res = self.on_change_callback(key, value)
                if asyncio.iscoroutine(res):
                    await res

    async def keys(self) -> list[str]:
        """Returns all keys from SQL backend."""
        if not await self._ensure_db():
            return list(self._cache.keys())

        from sqlalchemy import select

        async with self._session_factory() as session:
            result = await session.execute(select(self.StateEntry.key))
            return [row[0] for row in result.all()]

    def clear(self) -> None:
        """Clears local cache and schedules SQL table truncation."""
        self._cache.clear()
        if self._engine:

            async def _clear_db():
                async with self._engine.begin() as conn:
                    await conn.execute(self.StateEntry.__table__.delete())

            asyncio.create_task(_clear_db())

    def dump(self) -> dict[str, Any]:
        """Returns a copy of the local cache."""
        return deepcopy(self._cache)

    async def load(self) -> None:
        """Loads all state from SQL backend into local cache."""
        if not await self._ensure_db():
            return

        from sqlalchemy import select

        async with self._session_factory() as session:
            result = await session.execute(select(self.StateEntry))
            for entry in result.scalars():
                try:
                    self._cache[entry.key] = json.loads(entry.value)
                except json.JSONDecodeError:
                    self._cache[entry.key] = entry.value

    async def save(self) -> None:
        """Manual save trigger (no-op as set() already persists)."""
        pass

    async def close(self) -> None:
        """Closes the SQL engine."""
        if self._engine:
            await self._engine.dispose()
            self._engine = None
        self.logger.info("SQLBackend closed.")

    async def patch(self, key: str, partial_value: dict[str, Any]) -> None:
        """Differential update for SQL backend."""
        current = await self.get(key, {})
        if isinstance(current, dict) and isinstance(partial_value, dict):
            current.update(partial_value)
            await self.set(key, current)
        else:
            await self.set(key, partial_value)

    async def publish(self, channel: str, message: Any) -> None:
        """Publishes a message (simulated for SQLBackend via on_change_callback)."""
        self.logger.debug(f"PHASE 118: SQL publish to {channel}: {message}")
        if self.on_change_callback:
            res = self.on_change_callback(channel, message)
            if asyncio.iscoroutine(res):
                await res


class SharedStateManager:
    """
    Thread-safe shared state for inter-agent communication.
    Now supports pluggable backends (InMemory, Redis).
    """

    @inject
    def __init__(
        self,
        initial_state: dict[str, Any] | None = None,
        max_history: int = 100,
        backend: StateBackend | None = None,
        settings: Any = Provide["settings"],
        black_box: Any = Provide["black_box"],
        resource_scaler: Any = Provide["resource_scaler"],
        conflict_resolver: Any = Provide["conflict_resolver"],
    ) -> None:
        from src.config import get_settings

        self.settings = settings if not isinstance(settings, Provide) else get_settings()
        self.logger = get_logger(__name__)
        self.black_box = black_box if not isinstance(black_box, Provide) else get_black_box()
        self.resource_scaler = resource_scaler if not isinstance(resource_scaler, Provide) else get_resource_scaler()
        self._conflict_resolver = conflict_resolver if not isinstance(conflict_resolver, Provide) else None

        # PHASE 146: Self-Healing Fallback Backend
        self._fallback_backend = InMemoryBackend(initial_state=initial_state)
        self._error_count = 0
        self._using_fallback = False

        # Initialize backend
        if backend:
            self.backend = backend
        elif os.environ.get("USE_REDIS", "false").lower() == "true":
            # Auto-switch to Redis if env var is set
            self.backend = RedisBackend()
        else:
            # Default to InMemoryBackend with optional file persistence.
            is_test_mode = os.getenv("VO3LK3R_TEST_MODE", "").lower() in ("1", "true", "yes")
            state_file = None if is_test_mode else self.settings.state_file
            self.backend = InMemoryBackend(initial_state=initial_state, state_file=state_file)

        self._version = 0
        self._max_history = max_history
        self._history: list[StateVersion] = []
        self._checkpoints: dict[str, StateCheckpoint] = {}
        self._subscribers: dict[str, list[Callable]] = {}

        if _tracing_available and _tracer:
            self.tracer = _tracer
        else:
            self.tracer = None

        # Register callback for remote updates (Redis)
        self.backend.on_change_callback = self._handle_remote_update

        # PHASE 117: Register scaling callback for Redis backend
        if isinstance(self.backend, RedisBackend):
            self.resource_scaler.register_scaling_callback(
                resource_id="state_db_RedisBackend", callback=self._handle_scaling_event
            )

        # Record initial state in history
        state_snap = self.backend.dump()
        if state_snap:
            self._history.append(
                StateVersion.create(
                    version=0,
                    agent_name="system",
                    change_summary="Initial state",
                    state=state_snap,
                )
            )

    async def close(self) -> None:
        """Closes the shared state manager and its backend."""
        await self.backend.close()
        self.logger.info("SharedStateManager closed.")

    async def _handle_scaling_event(self, plan: dict[str, Any]):
        """Phase 117: Callback handler for predictive scaling events."""
        resource_id = plan.get("resource_id")
        action = plan.get("action")
        severity = plan.get("severity", "info")

        self.logger.warning(
            f"PHASE 117: SharedStateManager received scaling event for {resource_id}: {action} ({severity})"
        )

        if isinstance(self.backend, RedisBackend) and "RedisBackend" in resource_id:
            # Calculate new capacity
            current_max = self.backend.max_connections
            if action == "scale_up":
                # Increase by 50% or at least 5
                new_max = max(current_max + 5, int(current_max * 1.5))
                await self.backend.update_capacity(new_max)
            elif action == "scale_down":
                # Decrease by 20%, but not below 10
                new_max = max(10, int(current_max * 0.8))
                await self.backend.update_capacity(new_max)

    async def set(
        self,
        key: str,
        value: Any,
        agent_name: str = "unknown",
        change_summary: str = "",
    ) -> None:
        """Set a value in shared state via the configured backend."""
        start_time = time.time()

        # PHASE 146: Use fallback if primary backend is missing or known-broken
        target_backend = self.backend
        if target_backend is None or self._using_fallback:
            target_backend = self._fallback_backend
            if self.backend is None:
                self.logger.warning(f"PHASE 146: Primary backend is None. Using fallback for '{key}'")

        try:
            await target_backend.set(key, value)
            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_db_{target_backend.__class__.__name__}", usage_count=1, latency_ms=latency_ms
            )
            # Reset error count on success if we were using the primary
            if target_backend == self.backend:
                self._error_count = 0
                self._using_fallback = False

        except Exception as e:
            self.logger.error(f"PHASE 146: Backend error on 'set({key})': {e}")
            self._error_count += 1
            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_db_{target_backend.__class__.__name__}",
                usage_count=1,
                latency_ms=latency_ms,
                errors=1,
            )

            # Switch to fallback if errors exceed threshold
            if self._error_count >= 3 and not self._using_fallback:
                self.logger.critical("PHASE 146: Too many backend errors. Switching to InMemory fallback.")
                self._using_fallback = True
                # Retry with fallback immediately
                await self._fallback_backend.set(key, value)
            else:
                raise e

        self._record_change(key, value, agent_name, change_summary)

        self.logger.debug(f"State updated: {key} (v{self._version}) by {agent_name}")

        # PHASE 160: Conflict Detection (Self-Healing)
        if getattr(self, "_conflict_resolver", None) and agent_name != "orchestrator":
            # Get previous version for this key
            prev_version = self._history[-2] if len(self._history) >= 2 else None
            if prev_version:
                prev_val = prev_version.state.get(key)
                prev_agent = prev_version.agent_name
                if (
                    prev_val is not None
                    and prev_val != value
                    and prev_agent != agent_name
                    and prev_agent != "orchestrator"
                ):
                    self.logger.info(
                        f"PHASE 160: Potential conflict detected on '{key}' between {prev_agent} and {agent_name}"
                    )
                    # Trigger conflict resolution in background
                    # DEBUG: try sync call
                    await self._conflict_resolver.detect_conflict(
                        key=key, agent_a=prev_agent, value_a=prev_val, agent_b=agent_name, value_b=value
                    )

        await self._notify_subscribers(key, value, agent_name)

        if self.tracer:
            with self.tracer.start_as_current_span("state.set") as span:
                span.set_attribute("key", key)
                span.set_attribute("agent_name", agent_name)
                span.set_attribute("version", self._version)

    async def publish(self, channel: str, message: Any) -> None:
        """Phase 050: Publishes a message to a channel via the backend."""
        start_time = time.time()
        try:
            await self.backend.publish(channel, message)
            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_pub_{self.backend.__class__.__name__}", usage_count=1, latency_ms=latency_ms
            )
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_pub_{self.backend.__class__.__name__}",
                usage_count=1,
                latency_ms=latency_ms,
                errors=1,
            )
            raise e

    def _record_change(
        self,
        key: str,
        value: Any,
        agent_name: str = "unknown",
        change_summary: str = "",
    ) -> None:
        """Internal helper to update version, history and black box."""
        self._version += 1

        # PHASE 146: Use appropriate backend for dump
        target_backend = self.backend if (self.backend and not self._using_fallback) else self._fallback_backend

        # History record
        self._history.append(
            StateVersion.create(
                version=self._version,
                agent_name=agent_name,
                change_summary=change_summary or f"Updated {key}",
                state=target_backend.dump(),
            )
        )

        if len(self._history) > self._max_history:
            self._history.pop(0)

        # Black Box record
        self.black_box.record_event(
            event_type="state_mutation",
            agent_name=agent_name,
            details={"key": key, "version": self._version},
        )

    async def set_many(
        self,
        updates: dict[str, Any],
        agent_name: str = "unknown",
        change_summary: str = "",
    ) -> None:
        """Atomic batch update of multiple keys."""
        start_time = time.time()
        try:
            await self.backend.set_many(updates)

            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_db_{self.backend.__class__.__name__}",
                usage_count=len(updates),
                latency_ms=latency_ms,
            )
        except Exception as e:
            self.logger.error(f"Failed to batch update state: {e}")
            raise e

        self._version += 1

        # History record
        self._history.append(
            StateVersion.create(
                version=self._version,
                agent_name=agent_name,
                change_summary=change_summary or f"Batch update ({len(updates)} keys)",
                state=self.backend.dump(),
            )
        )

        if len(self._history) > self._max_history:
            self._history.pop(0)

        # Black Box record
        self.black_box.record_event(
            event_type="state_mutation_batch",
            agent_name=agent_name,
            details={"keys": list(updates.keys()), "version": self._version},
        )

        # Notify subscribers for each key
        for key, value in updates.items():
            await self._notify_subscribers(key, value, agent_name)

        # PHASE 146: OpenTelemetry Tracing
        if self.tracer:
            with self.tracer.start_as_current_span("state.set_many") as span:
                span.set_attribute("batch.size", len(updates))
                span.set_attribute("agent_name", agent_name)
                span.set_attribute("version", self._version)

    def set_sync(
        self,
        key: str,
        value: Any,
        agent_name: str = "unknown",
        change_summary: str = "",
    ) -> None:
        """Truly synchronous version of set() (Phase 111)."""
        start_time = time.time()
        try:
            # Check if backend supports set_sync
            if hasattr(self.backend, "set_sync"):
                self.backend.set_sync(key, value)
            else:
                # Fallback to the old way if backend is not updated
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        future = asyncio.run_coroutine_threadsafe(self.backend.set(key, value), loop)
                        future.result()
                    else:
                        loop.run_until_complete(self.backend.set(key, value))
                except RuntimeError:
                    asyncio.run(self.backend.set(key, value))

            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_db_{self.backend.__class__.__name__}", usage_count=1, latency_ms=latency_ms
            )
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_db_{self.backend.__class__.__name__}",
                usage_count=1,
                latency_ms=latency_ms,
                errors=1,
            )
            raise e

        self._record_change(key, value, agent_name, change_summary)
        self.logger.debug(f"State updated (sync): {key} (v{self._version}) by {agent_name}")

    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from shared state (sync)."""
        start_time = time.time()

        # PHASE 146: Use fallback if primary backend is missing or known-broken
        target_backend = self.backend
        if target_backend is None or self._using_fallback:
            target_backend = self._fallback_backend

        try:
            result = target_backend.get(key, default)
            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_db_{target_backend.__class__.__name__}", usage_count=1, latency_ms=latency_ms
            )
            return result
        except Exception as e:
            self.logger.error(f"PHASE 146: Backend error on 'get({key})': {e}")
            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_db_{target_backend.__class__.__name__}",
                usage_count=1,
                latency_ms=latency_ms,
                errors=1,
            )
            # Try fallback as a last resort
            if target_backend != self._fallback_backend:
                return self._fallback_backend.get(key, default)
            raise e

    async def create_snapshot(self, snapshot_name: str | None = None) -> str:
        """
        Phase 110: Ecosystem Snapshot.
        Creates a named snapshot of the current state and history.
        """
        now = datetime.now()
        snap_id = snapshot_name or f"snap_{now.strftime('%Y%m%d_%H%M%S')}"
        snap_dir = Path(self.settings.repo_root) / "data" / "snapshots" / snap_id
        snap_dir.mkdir(parents=True, exist_ok=True)

        # Save current state
        state_file = snap_dir / "state.json"
        self.dump_state(state_file)

        # Save history
        history_file = snap_dir / "history.json"
        history_data = [
            {
                "version": v.version,
                "timestamp": v.timestamp,
                "agent_name": v.agent_name,
                "change_summary": v.change_summary,
                "state": v.state,
            }
            for v in self._history
        ]
        history_file.write_text(json.dumps(history_data, indent=2, default=str), encoding="utf-8")

        # PHASE 115: Save checkpoints
        checkpoints_file = snap_dir / "checkpoints.json"
        checkpoints_data = {
            label: {
                "label": cp.label,
                "version": cp.version,
                "timestamp": cp.timestamp,
                "agent_name": cp.agent_name,
                "metadata": cp.metadata,
            }
            for label, cp in self._checkpoints.items()
        }
        checkpoints_file.write_text(json.dumps(checkpoints_data, indent=2, default=str), encoding="utf-8")

        self.logger.info(f"Snapshot created: {snap_id}")
        return snap_id

    async def restore_snapshot(self, snap_id: str) -> bool:
        """
        Phase 110: Ecosystem Rollback/Restore.
        Restores state and history from a named snapshot.
        """
        snap_dir = Path(self.settings.repo_root) / "data" / "snapshots" / snap_id
        if not snap_dir.exists():
            self.logger.error(f"Snapshot not found: {snap_id}")
            return False

        try:
            # Restore state
            state_file = snap_dir / "state.json"
            if state_file.exists():
                content = state_file.read_text(encoding="utf-8")
                new_state = json.loads(content)
                # Apply to backend
                for k, v in new_state.items():
                    await self.backend.set(k, v)

            # Restore history
            history_file = snap_dir / "history.json"
            if history_file.exists():
                content = history_file.read_text(encoding="utf-8")
                history_data = json.loads(content)
                self._history = [
                    StateVersion(
                        version=h["version"],
                        timestamp=h["timestamp"],
                        agent_name=h["agent_name"],
                        change_summary=h["change_summary"],
                        state=h["state"],
                    )
                    for h in history_data
                ]
                if self._history:
                    self._version = self._history[-1].version

            # PHASE 115: Restore checkpoints
            checkpoints_file = snap_dir / "checkpoints.json"
            if checkpoints_file.exists():
                content = checkpoints_file.read_text(encoding="utf-8")
                cp_data = json.loads(content)
                self._checkpoints = {
                    label: StateCheckpoint(
                        label=data["label"],
                        version=data["version"],
                        timestamp=data["timestamp"],
                        agent_name=data["agent_name"],
                        metadata=data["metadata"],
                    )
                    for label, data in cp_data.items()
                }

            self.logger.info(f"Snapshot restored: {snap_id}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to restore snapshot {snap_id}: {e}")
            return False

    async def _handle_remote_update(self, key: str, value: Any):
        """Internal callback for backend updates (e.g. from Redis Pub/Sub)."""
        self._version += 1
        # We don't record remote updates in history to avoid infinite loops
        # or history bloat across processes, but we notify local subscribers.
        self.logger.debug(f"Remote state update received: {key} (v{self._version})")
        await self._notify_subscribers(key, value, agent_name="remote")

    async def rollback(self, to_version: int) -> bool:
        """
        Rollback state to a previous version.
        Creates a NEW version in history that matches the target version's state.
        """
        target_entry = None
        # Search from the end to find the most recent occurrence of this version number
        for version_entry in reversed(self._history):
            if version_entry.version == to_version:
                target_entry = version_entry
                break

        if target_entry:
            # Clear backend and apply target state
            self.backend.clear()
            for k, v in target_entry.state.items():
                await self.backend.set(k, v)

            # Increment version and record as a new mutation
            self._version += 1
            self._history.append(
                StateVersion(
                    version=self._version,
                    timestamp=datetime.now().isoformat(),
                    agent_name="system",
                    change_summary=f"Rollback to version {to_version}",
                    state=self.backend.dump(),
                )
            )

            if len(self._history) > self._max_history:
                self._history.pop(0)

            self.logger.info(f"Rolled back to state of version {to_version} (New version: {self._version})")
            return True

        self.logger.error(f"Rollback failed: Version {to_version} not found in history.")
        return False

    async def set_checkpoint(self, label: str, agent_name: str = "system", metadata: dict | None = None) -> str:
        """
        Phase 115: Create a named semantic checkpoint.
        """
        checkpoint = StateCheckpoint(
            label=label,
            version=self._version,
            timestamp=datetime.now().isoformat(),
            agent_name=agent_name,
            metadata=metadata or {},
        )
        self._checkpoints[label] = checkpoint
        self.logger.info(f"PHASE 115: Checkpoint created: '{label}' (v{self._version})")
        return label

    async def rollback_to_checkpoint(self, label: str) -> bool:
        """
        Phase 115: Rollback to a named checkpoint.
        """
        checkpoint = self._checkpoints.get(label)
        if not checkpoint:
            self.logger.error(f"Checkpoint not found: {label}")
            return False

        success = await self.rollback(checkpoint.version)
        if success:
            self.logger.info(f"PHASE 115: Rolled back to checkpoint '{label}' (v{checkpoint.version})")
        return success

    async def semantic_rollback(self, criteria: Callable[[dict[str, Any]], bool]) -> bool:
        """
        Phase 115: Find the most recent version that matches criteria and rollback.
        """
        for version_entry in reversed(self._history):
            if criteria(version_entry.state):
                self.logger.info(f"PHASE 115: Found matching state at version {version_entry.version}. Rolling back.")
                return await self.rollback(version_entry.version)

        self.logger.warning("PHASE 115: No state found matching semantic criteria.")
        return False

    def get_checkpoints(self) -> dict[str, StateCheckpoint]:
        return self._checkpoints.copy()

    def get_history(self, limit: int = 10) -> list[StateVersion]:
        return list(reversed(self._history[-limit:]))

    def get_version(self) -> int:
        return self._version

    def keys(self) -> list[str]:
        return self.backend.keys()

    def get_all_keys(self) -> list[str]:
        return self.backend.keys()

    def prune_history(self, keep_last: int = 100) -> int:
        """Prune history to keep only the last N versions. Returns number of pruned items."""
        if len(self._history) <= keep_last:
            return 0

        pruned_count = len(self._history) - keep_last
        self._history = self._history[-keep_last:]
        self.logger.info(f"Pruned {pruned_count} history items (keeping last {keep_last}).")
        return pruned_count

    def subscribe(self, key_pattern: str, callback: Callable) -> None:
        if key_pattern not in self._subscribers:
            self._subscribers[key_pattern] = []
        self._subscribers[key_pattern].append(callback)

    async def _notify_subscribers(self, key: str, value: Any, agent_name: str) -> None:
        for pattern, callbacks in self._subscribers.items():
            if fnmatch.fnmatch(key, pattern):
                for callback in callbacks:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            await callback(key, value, agent_name)
                        else:
                            callback(key, value, agent_name)
                    except Exception as e:
                        self.logger.error(f"Subscriber failed: {e}")

    def dump_state(self, output_path: Path | None = None) -> dict[str, Any]:
        state = self.backend.dump()
        if output_path:
            output_path.write_text(json.dumps(state, indent=2, default=str), encoding="utf-8")
        return state

    async def load_from_file_async(self, path: Path) -> None:
        # Redirect to backend if it's an InMemoryBackend
        if isinstance(self.backend, InMemoryBackend):
            self.backend._state_file = path
            await self.backend.load()

    async def save_to_file_async(self, path: Path) -> None:
        if isinstance(self.backend, InMemoryBackend):
            self.backend._state_file = path
            await self.backend.save()

    def load_from_file(self, path: Path) -> None:
        # Legacy support
        if isinstance(self.backend, InMemoryBackend):
            self.backend._state_file = path
            # Sync load
            if path.exists():
                text = path.read_text(encoding="utf-8").strip()
                if not text:
                    logger.warning(f"State file {path} is empty. Skipping load.")
                    return
                try:
                    self.backend._state = json.loads(text)
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to decode state file {path}: {e}")

    def save_to_file(self, path: Path) -> None:
        # Legacy support
        if isinstance(self.backend, InMemoryBackend):
            self.backend._state_file = path
            content = json.dumps(self.backend._state, indent=2, default=str)
            path.write_text(content, encoding="utf-8")


async def reset_shared_state_singleton_async() -> None:
    """Async reset of the global shared state manager singleton (Phase 111)."""
    global _GLOBAL_STATE
    if _GLOBAL_STATE is not None:
        await _GLOBAL_STATE.close()
        _GLOBAL_STATE = None

    global _shared_state_instance
    if _shared_state_instance is not None:
        await _shared_state_instance.close()
        _shared_state_instance = None


# Deleted duplicate get_shared_state_manager


__all__ = [
    "SharedStateManager",
    "StateVersion",
    "get_shared_state_manager",
    "reset_shared_state_singleton",
    "reset_shared_state_singleton_async",
]
