"""
Tests for Run Context Management.
"""

import threading

from src.run_context import get_run_id, run_context


def test_run_context_basic():
    """Test basic context manager usage."""
    assert get_run_id() == "unknown"

    with run_context() as run_id:
        assert get_run_id() == run_id
        assert run_id != "unknown"

    assert get_run_id() == "unknown"


def test_run_context_explicit_id():
    """Test providing an explicit run_id."""
    my_id = "custom-id-123"
    with run_context(my_id):
        assert get_run_id() == my_id


def test_run_context_nesting():
    """Test nested contexts (should behave like a stack)."""
    with run_context("outer"):
        assert get_run_id() == "outer"

        with run_context("inner"):
            assert get_run_id() == "inner"

        assert get_run_id() == "outer"


def test_run_context_threading():
    """Test context isolation across threads."""
    results = {}

    def worker(name):
        with run_context(f"run-{name}"):
            results[name] = get_run_id()

    t1 = threading.Thread(target=worker, args=("1",))
    t2 = threading.Thread(target=worker, args=("2",))

    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert results["1"] == "run-1"
    assert results["2"] == "run-2"
