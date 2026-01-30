# Vo3lk3r Locking & Concurrency Guide

## Core Principles
1. **Writers Lock, Readers Wait**: Always acquire an exclusive lock before writing to shared CSVs.
2. **FileLock Protocol**: Use `src.locking` wrapper, never raw `open()` for shared state.
3. **Isolation**: Write outputs to unique paths (`output/{agent}/{id}`).

## Standard Patterns

### 1. Safe Queue Consumption (Writer)
```python
from src.locking import get_content_queue_lock

lock = get_content_queue_lock(ssot_root)
if lock:
    with lock:
        # Critical Section
        data = load_queue()
        process(data)
        save_queue(data)
```

### 2. Safe Snapshot (Reader)
```python
# Check if resource is locked before snapshotting
lock_path = file_path.with_suffix(".lock")
if lock_path.exists():
    # Option A: Skip
    logger.warning(f"Skipping locked resource: {file_path}")
    # Option B: Wait (with timeout)
    with FileLock(lock_path, timeout=5):
        copy_file(file_path)
```
