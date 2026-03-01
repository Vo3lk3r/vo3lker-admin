from pathlib import Path

from scripts.telegram_bot_bridge import _extract_message, _read_state, _shorten, _write_state


def test_extract_message_from_update() -> None:
    update = {
        "update_id": 1,
        "message": {
            "chat": {"id": 12345},
            "text": "/health",
        },
    }
    parsed = _extract_message(update)
    assert parsed == ("12345", "/health")


def test_extract_message_ignores_non_text() -> None:
    update = {"update_id": 2, "message": {"chat": {"id": 12345}}}
    assert _extract_message(update) is None


def test_state_roundtrip() -> None:
    state_path = Path("sandbox/experiments/test_telegram_bot_state.json")
    state_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        _write_state(state_path, {"offset": 42})
        data = _read_state(state_path)
        assert data["offset"] == 42
    finally:
        if state_path.exists():
            state_path.unlink()


def test_shorten_truncates() -> None:
    text = "x" * 4000
    out = _shorten(text, limit=100)
    assert len(out) == 100
    assert out.endswith("...")
