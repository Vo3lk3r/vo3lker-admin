from __future__ import annotations

from typing import Any, Callable


def _runtime_attr(name: str) -> Callable[..., Any]:
    from vo3lkr_runner import command_bus as runtime

    return getattr(runtime, name)


def enqueue_command(*args: Any, **kwargs: Any) -> Any:
    return _runtime_attr("enqueue_command")(*args, **kwargs)


def dispatch_next_command(*args: Any, **kwargs: Any) -> Any:
    return _runtime_attr("dispatch_next_command")(*args, **kwargs)


def snapshot_command(*args: Any, **kwargs: Any) -> Any:
    return _runtime_attr("snapshot_command")(*args, **kwargs)


def enqueue_dispatch_command(*args: Any, **kwargs: Any) -> Any:
    return _runtime_attr("enqueue_dispatch_command")(*args, **kwargs)


def main() -> int:
    return _runtime_attr("main")()

__all__ = [
    "dispatch_next_command",
    "enqueue_command",
    "enqueue_dispatch_command",
    "main",
    "snapshot_command",
]
