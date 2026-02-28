import src.connectors.telegram_control_plane as tcp


def test_dispatch_auth_denied() -> None:
    res = tcp.dispatch(
        message_text="/health",
        chat_id="999",
        allowed_chat_ids={"123"},
        execute=False,
    )
    assert not res.ok
    assert "AUTH_DENY" in res.message
    assert not res.executed


def test_dispatch_unknown_command() -> None:
    res = tcp.dispatch(
        message_text="/unknown",
        chat_id="123",
        allowed_chat_ids={"123"},
        execute=False,
    )
    assert not res.ok
    assert "Unknown command" in res.message


def test_dispatch_autopilot_blocked_by_kill_switch(monkeypatch) -> None:
    monkeypatch.setenv("AUTOPILOT_OFF", "1")
    res = tcp.dispatch(
        message_text="/autopilot_now",
        chat_id="123",
        allowed_chat_ids={"123"},
        execute=False,
    )
    assert not res.ok
    assert "KILL_SWITCH" in res.message


def test_dispatch_health_dry_run_builds_command() -> None:
    res = tcp.dispatch(
        message_text="/health",
        chat_id="123",
        allowed_chat_ids={"123"},
        execute=False,
    )
    assert res.ok
    assert not res.executed
    assert res.command is not None
    assert res.command[0] == "pwsh"


def test_dispatch_secrets_status_without_report() -> None:
    # Make test deterministic even if a local report exists.
    tcp._latest_status_report = lambda _repo_root: None  # type: ignore[assignment]
    res = tcp.dispatch(
        message_text="/secrets_status",
        chat_id="123",
        allowed_chat_ids={"123"},
        execute=False,
    )
    assert not res.ok
    assert "SECRETS_STATUS" in res.message


def test_dispatch_verify_blocked_when_secrets_gate_enforced(monkeypatch) -> None:
    monkeypatch.setenv("SECRETS_GATE_ENFORCE", "1")
    tcp._latest_status_report = lambda _repo_root: None  # type: ignore[assignment]
    res = tcp.dispatch(
        message_text="/verify_now",
        chat_id="123",
        allowed_chat_ids={"123"},
        execute=False,
    )
    assert not res.ok
    assert "SECRETS_GATE blocked" in res.message
