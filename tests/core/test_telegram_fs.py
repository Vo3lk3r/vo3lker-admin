from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.connectors import telegram_fs as tfs
from src.connectors.base import Message


def test_list_messages_skips_parse_failures(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    inbox = tmp_path / "telegram"
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "ok.txt").write_text("FROM: user\n\nhello", encoding="utf-8")
    (inbox / "bad.txt").write_text("FROM: user\n\nbad", encoding="utf-8")

    def _parse(text, source_path):
        if source_path.name == "bad.txt":
            raise RuntimeError("parse failed")
        return SimpleNamespace(header={"FROM": "u"}, body="body", tags_raw=("a",), attachments=[])

    monkeypatch.setattr(tfs, "parse_tagging_spec_v1", _parse)
    c = tfs.TelegramFsConnector()
    msgs = c.list_messages(project_root=tmp_path, inbox_dir=inbox)
    assert len(msgs) == 1
    assert msgs[0].message_id == "ok"


def test_list_messages_handles_non_dict_parsed_fields(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    inbox = tmp_path / "telegram"
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "x.txt").write_text("x", encoding="utf-8")

    monkeypatch.setattr(
        tfs,
        "parse_tagging_spec_v1",
        lambda **_kwargs: SimpleNamespace(header="bad", body=None, tags_raw=["t1"], attachments="bad"),
    )
    c = tfs.TelegramFsConnector()
    msgs = c.list_messages(project_root=tmp_path, inbox_dir=inbox)
    assert len(msgs) == 1
    assert msgs[0].sender == "telegram"
    assert msgs[0].subject == "(no subject)"
    assert msgs[0].tags == ("t1",)


def test_mark_processed_handles_collisions_and_non_path(tmp_path: Path):
    inbox = tmp_path / "telegram"
    inbox.mkdir(parents=True, exist_ok=True)
    src = inbox / "msg.txt"
    src.write_text("a", encoding="utf-8")
    processed = inbox / "_processed"
    processed.mkdir(parents=True, exist_ok=True)
    (processed / "msg.txt").write_text("existing", encoding="utf-8")

    c = tfs.TelegramFsConnector()
    msg = Message(
        connector="telegram",
        message_id="msg",
        received_at_iso="x",
        sender="s",
        subject="sub",
        body="b",
        tags=(),
        header={},
        source_path=src,
        attachments=(),
    )
    c.mark_processed(msg, project_root=tmp_path, inbox_dir=inbox)
    assert not src.exists()
    assert (processed / "msg__processed1.txt").exists()

    bad_msg = Message(
        connector="telegram",
        message_id="x",
        received_at_iso="x",
        sender="s",
        subject="s",
        body="b",
        tags=(),
        header={},
        source_path=Path("dummy"),
        attachments=(),
    )
    # Monkey-patch invalid runtime type after construction for guard coverage.
    object.__setattr__(bad_msg, "source_path", "not-a-path")  # type: ignore[arg-type]
    c.mark_processed(bad_msg, project_root=tmp_path, inbox_dir=inbox)
