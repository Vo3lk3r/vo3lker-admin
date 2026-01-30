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
import time
from collections.abc import Callable
from contextlib import asynccontextmanager, contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from src.config import get_settings
from src.governance.black_box import get_black_box
from src.governance.resource_scaler import get_resource_scaler
from src.logging_config import get_logger

from dependency_injector.wiring import inject, Provide

try:
    from src.tracing import get_tracer

    _tracer = get_tracer(__name__)
    _tracing_available = True
except Exception:
    _tracer = None
    _tracing_available = False


logger = get_logger(__name__)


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

    on_change_callback: Callable[[str, Any], None] | None = None


class InMemoryBackend:
    """Default in-memory backend with file persistence."""

    def __init__(self, initial_state: dict[str, Any] | None = None, state_file: Path | None = None) -> None:
        self._state: dict[str, Any] = deepcopy(initial_state or {})
        self._lock = asyncio.Lock()
        self._state_file = state_file
        self.logger = get_logger(f"{__name__}.InMemoryBackend")
        self._save_task: asyncio.Task | None = None
        self._pending_save = False
        self.on_change_callback: Callable[[str, Any], None] | None = None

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

    async def set_many(self, updates: dict[str, Any]) -> None:
        async with self._lock:
            for key, value in updates.items():
                obj = self._state
                parts = key.split(".")
                for part in parts[:-1]:
                    if part not in obj:
                        obj[part] = {}
                    obj = obj[part]
                obj[parts[-1]] = value

            if self._state_file:
                # Trigger background save instead of awaiting it
                self._trigger_background_save()

    def _trigger_background_save(self) -> None:
        """Triggers a debounced background save."""
        if self._pending_save:
            return

        self._pending_save = True

        async def _debounced_save():
            try:
                # Debounce: wait a bit for more changes
                await asyncio.sleep(0.1)
                await self.save()
            finally:
                self._pending_save = False
                self._save_task = None

        if self._save_task is None or self._save_task.done():
            self._save_task = asyncio.create_task(_debounced_save())

    def keys(self) -> list[str]:
        return list(self._state.keys())

    def clear(self) -> None:
        self._state.clear()
        if self._state_file:
            self._trigger_background_save()

    def dump(self) -> dict[str, Any]:
        return deepcopy(self._state)

    async def load(self) -> None:
        if not self._state_file or not self._state_file.exists():
            return
        try:
            content = await asyncio.to_thread(self._state_file.read_text, encoding="utf-8")

            # PHASE 145: Attempt quantum decryption if encryption is enabled
            settings = get_settings()
            if settings.state_encryption_enabled:
                from src.security.quantum_resilience import get_quantum_manager

                quantum_manager = get_quantum_manager()
                try:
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
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except Exception as e:
                    # FIX #5: Log cleanup errors instead of silently suppressing
                    self.logger.warning(f"Failed to cleanup temp file {temp_path}: {e}")

    async def close(self) -> None:
        """Closes the backend and waits for pending saves."""
        if self._save_task and not self._save_task.done():
            try:
                await self._save_task
            except asyncio.CancelledError:
                pass
            except Exception as e:
                self.logger.error(f"Error during final save: {e}")
        self._save_task = None
        self.logger.info("InMemoryBackend closed.")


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


@asynccontextmanager
async def _async_file_lock(lock_path: Path, timeout_s: float = 40.0, poll_s: float = 0.1):
    """Async-friendly file lock for inter-process synchronization with stale lock detection."""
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
                # Phase 115+: Check if lock file is empty or too old
                mtime = lock_path.stat().st_mtime
                age = time.time() - mtime

                content = lock_path.read_text(encoding="utf-8").strip()
                if content:
                    pid = int(content)
                    if not _is_pid_running(pid):
                        logger.warning(f"Detected stale lock file {lock_path} from PID {pid}. Removing.")
                        lock_path.unlink(missing_ok=True)
                        continue
                elif age > 5.0:
                    # Empty lock file older than 5 seconds is likely stale
                    logger.warning(f"Detected empty stale lock file {lock_path} (age: {age:.1f}s). Removing.")
                    lock_path.unlink(missing_ok=True)
                    continue
            except (ValueError, OSError, ProcessLookupError):
                pass

            if time.monotonic() - start >= timeout_s:
                raise TimeoutError(f"Timed out acquiring lock {lock_path} after {timeout_s}s") from None

            # Phase 104+: Randomized jitter to prevent thundering herd
            jitter = random.uniform(0.5, 1.5)
            await asyncio.sleep(poll_s * jitter)
        except OSError as e:
            if not lock_path.parent.exists():
                lock_path.parent.mkdir(parents=True, exist_ok=True)
                continue
            raise e
    try:
        # Phase 115+: Ensure PID is written immediately and flushed
        pid_str = str(os.getpid())
        os.write(fd, pid_str.encode("utf-8"))
        # No os.fsync for performance, but the close will handle it
        yield
    except GeneratorExit:
        # Phase 111: Handle generator exit to avoid aclose() RuntimeError
        logger.debug(f"File lock generator for {lock_path} exiting.")
        raise
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError as e:
                logger.warning(f"Error closing lock fd: {e}")

            try:
                if lock_path.exists():
                    lock_path.unlink()
            except OSError as e:
                logger.warning(f"Error removing lock file {lock_path}: {e}")


_shared_state_instance = None


def get_shared_state_manager(max_history: int = 100) -> SharedStateManager:
    """Factory function to retrieve the SharedStateManager singleton instance."""
    global _shared_state_instance
    if _shared_state_instance is None:
        settings = get_settings()
        backend = None
        if settings.state_backend == "redis":
            backend = RedisBackend(redis_url=settings.redis_url)
        _shared_state_instance = SharedStateManager(max_history=max_history, backend=backend)
    return _shared_state_instance


def reset_shared_state_singleton():
    """Reset the singleton instance (for testing)."""
    global _shared_state_instance
    if _shared_state_instance:
        # Try to close if backend has a close method?
        # But this is sync. Tests usually don't care about closing properly if resetting for fresh state.
        pass
    _shared_state_instance = None


@contextmanager
def _file_lock(lock_path: Path, timeout_s: float = 20.0, poll_s: float = 0.1):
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
                pass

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

    def __init__(self, redis_url: str = "redis://localhost:6379") -> None:
        self.redis_url = redis_url
        self.logger = get_logger(f"{__name__}.RedisBackend")
        self._cache: dict[str, Any] = {}
        self._redis: Any = None
        self._pubsub: Any = None
        self._key_prefix = "vo3lkr:state"
        self._pubsub_task: asyncio.Task | None = None
        self.on_change_callback: Callable[[str, Any], None] | None = None

    async def _ensure_redis(self):
        if self._redis is None:
            import redis.asyncio as redis
            from redis.asyncio.connection import ConnectionPool

            self.logger.info(f"Connecting to Redis at {self.redis_url}")
            try:
                # Phase 111: Production-ready connection settings
                pool = ConnectionPool.from_url(
                    self.redis_url,
                    decode_responses=True,
                    max_connections=20,
                    socket_timeout=5.0,
                    socket_connect_timeout=5.0,
                    retry_on_timeout=True,
                )
                self._redis = redis.Redis(connection_pool=pool)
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
        """Checks if Redis is reachable."""
        try:
            await self._ensure_redis()
            return await self._redis.ping()
        except Exception as e:
            self.logger.error(f"Redis health check failed: {e}")
            return False

    async def close(self):
        """Closes the Redis connection and cancels background tasks."""
        if self._pubsub_task:
            self._pubsub_task.cancel()
            try:
                # Give it a tiny bit of time to cancel
                await asyncio.wait_for(self._pubsub_task, timeout=0.5)
            except (asyncio.CancelledError, asyncio.TimeoutError):
                pass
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

    async def _listen_for_updates(self):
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
                    # PHASE 145: Attempt quantum decryption if enabled
                    try:
                        if quantum_manager:
                            data = quantum_manager.decrypt_data(raw_data)
                        else:
                            data = json.loads(raw_data)
                    except Exception:
                        # Fallback for non-encrypted legacy messages if any
                        try:
                            data = json.loads(raw_data)
                        except Exception as e:
                            self.logger.error(f"Failed to decode Redis update: {e}")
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

    def keys(self) -> list[str]:
        return list(self._cache.keys())

    def dump(self) -> dict[str, Any]:
        return deepcopy(self._cache)

    async def load(self) -> None:
        """Loads all state from Redis into local cache."""
        await self._ensure_redis()
        pattern = f"{self._key_prefix}:*"
        keys = await self._redis.keys(pattern)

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
            if val_raw:
                try:
                    # PHASE 145: Decrypt if enabled
                    if quantum_manager:
                        try:
                            val = quantum_manager.decrypt_data(val_raw)
                        except Exception:
                            val = json.loads(val_raw)
                    else:
                        val = json.loads(val_raw)

                    # Nest into new_state
                    parts = key.split(".")
                    obj = new_state
                    for part in parts[:-1]:
                        if part not in obj:
                            obj[part] = {}
                        obj = obj[part]
                    obj[parts[-1]] = val
                except json.JSONDecodeError:
                    continue

        self._cache = new_state
        self.logger.info(f"Loaded {len(keys)} keys from Redis.")

    async def save(self) -> None:
        # With Redis, set() already persists.
        pass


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
        from src.governance.black_box import get_black_box
        from src.governance.resource_scaler import get_resource_scaler

        self.settings = settings if not isinstance(settings, Provide) else get_settings()
        self.logger = get_logger(__name__)
        self.black_box = black_box if not isinstance(black_box, Provide) else get_black_box()
        self.resource_scaler = resource_scaler if not isinstance(resource_scaler, Provide) else get_resource_scaler()
        self._conflict_resolver = conflict_resolver if not isinstance(conflict_resolver, Provide) else None

        # Initialize backend
        if backend:
            self.backend = backend
        elif os.environ.get("USE_REDIS", "false").lower() == "true":
            # Auto-switch to Redis if env var is set
            self.backend = RedisBackend()
        else:
            # Default to InMemoryBackend with file persistence
            self.backend = InMemoryBackend(initial_state=initial_state, state_file=self.settings.state_file)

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

        # Record initial state in history
        state_snap = self.backend.dump()
        if state_snap:
            self._history.append(
                StateVersion(
                    version=0,
                    timestamp=datetime.now().isoformat(),
                    agent_name="system",
                    change_summary="Initial state",
                    state=state_snap,
                )
            )

    async def close(self) -> None:
        """Closes the shared state manager and its backend."""
        await self.backend.close()
        self.logger.info("SharedStateManager closed.")

    async def set(
        self,
        key: str,
        value: Any,
        agent_name: str = "unknown",
        change_summary: str = "",
    ) -> None:
        """Set a value in shared state via the configured backend."""
        start_time = time.time()
        try:
            await self.backend.set(key, value)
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

        self._version += 1

        # Record in history
        self._history.append(
            StateVersion(
                version=self._version,
                timestamp=datetime.now().isoformat(),
                agent_name=agent_name,
                change_summary=change_summary or f"Set {key}",
                state=self.backend.dump(),
            )
        )

        if len(self._history) > self._max_history:
            self._history.pop(0)

        # PHASE 110: Record in Black Box
        self.black_box.record_event(
            event_type="state_mutation",
            agent_name=agent_name,
            details={"key": key, "version": self._version, "change_summary": change_summary},
        )

        self.logger.debug(f"State updated: {key} (v{self._version}) by {agent_name}")

        # PHASE 160: Conflict Detection (Self-Healing)
        if hasattr(self, "_conflict_resolver") and agent_name != "orchestrator":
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
                    asyncio.create_task(
                        self._conflict_resolver.detect_conflict(
                            key=key, agent_a=prev_agent, value_a=prev_val, agent_b=agent_name, value_b=value
                        )
                    )

        await self._notify_subscribers(key, value, agent_name)

        if self.tracer:
            with self.tracer.start_as_current_span("state.set") as span:
                span.set_attribute("key", key)
                span.set_attribute("agent_name", agent_name)
                span.set_attribute("version", self._version)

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
            StateVersion(
                version=self._version,
                timestamp=datetime.now().isoformat(),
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
        """Synchronous version of set()."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If we are in an async loop, we can't use run_until_complete.
                # This is a bit of a hack, but for sync callers in an async world:
                future = asyncio.run_coroutine_threadsafe(self.set(key, value, agent_name, change_summary), loop)
                future.result()
            else:
                loop.run_until_complete(self.set(key, value, agent_name, change_summary))
        except RuntimeError:
            # No event loop exists in this thread
            asyncio.run(self.set(key, value, agent_name, change_summary))

    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from shared state (sync)."""
        start_time = time.time()
        try:
            result = self.backend.get(key, default)
            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_db_{self.backend.__class__.__name__}", usage_count=1, latency_ms=latency_ms
            )
            return result
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            self.resource_scaler.record_metrics(
                resource_id=f"state_db_{self.backend.__class__.__name__}",
                usage_count=1,
                latency_ms=latency_ms,
                errors=1,
            )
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
                self.backend._state = json.loads(path.read_text(encoding="utf-8"))

    def save_to_file(self, path: Path) -> None:
        # Legacy support
        if isinstance(self.backend, InMemoryBackend):
            self.backend._state_file = path
            content = json.dumps(self.backend._state, indent=2, default=str)
            path.write_text(content, encoding="utf-8")


__all__ = [
    "SharedStateManager",
    "StateVersion",
]
