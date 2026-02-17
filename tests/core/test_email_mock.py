from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from src.connectors import email_mock as em
from src.connectors.base import Message


def test_list_messages_skips_parse_errors(monkeypatch, tmp_path: Path):
    inbox = tmp_path / "email"
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "ok.txt").write_text("FROM: user\n\nok", encoding="utf-8")
    (inbox / "bad.txt").write_text("FROM: user\n\nbad", encoding="utf-8")

    def _parse(text, source_path):
        if source_path.name == "bad.txt":
            raise RuntimeError("parse failed")
        return SimpleNamespace(header={"FROM": "u"}, body="b", tags_raw=("x",), attachments=[])

    monkeypatch.setattr(em, "parse_tagging_spec_v1", _parse)
    c = em.EmailMockConnector()
    out = c.list_messages(project_root=tmp_path, inbox_dir=inbox)
    assert len(out) == 1
    assert out[0].message_id == "ok"


def test_list_messages_handles_non_dict_parsed_fields(monkeypatch, tmp_path: Path):
    inbox = tmp_path / "email"
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "x.txt").write_text("x", encoding="utf-8")
    monkeypatch.setattr(
        em,
        "parse_tagging_spec_v1",
        lambda **_kwargs: SimpleNamespace(header="bad", body=None, tags_raw=["a"], attachments="bad"),
    )
    c = em.EmailMockConnector()
    out = c.list_messages(project_root=tmp_path, inbox_dir=inbox)
    assert len(out) == 1
    assert out[0].sender == "email"
    assert out[0].tags == ("a",)


def test_mark_processed_handles_collisions_and_invalid_source(tmp_path: Path):
    inbox = tmp_path / "email"
    inbox.mkdir(parents=True, exist_ok=True)
    src = inbox / "m.txt"
    src.write_text("x", encoding="utf-8")
    processed = inbox / "_processed"
    processed.mkdir(parents=True, exist_ok=True)
    (processed / "m.txt").write_text("existing", encoding="utf-8")
    c = em.EmailMockConnector()
    msg = Message(
        connector="email",
        message_id="m",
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
    assert (processed / "m__processed1.txt").exists()

    bad_msg = Message(
        connector="email",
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
    object.__setattr__(bad_msg, "source_path", "bad")  # type: ignore[arg-type]
    c.mark_processed(bad_msg, project_root=tmp_path, inbox_dir=inbox)
