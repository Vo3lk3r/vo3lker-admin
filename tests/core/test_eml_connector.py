from __future__ import annotations

from pathlib import Path

from src.connectors.eml import EmlConnector


def _write_eml(path: Path, subject: str = "Hello", sender: str = "a@example.com", body: str = "Body"):
    path.write_text(
        f"From: {sender}\nTo: b@example.com\nSubject: {subject}\nMIME-Version: 1.0\nContent-Type: text/plain; charset=utf-8\n\n{body}\n",
        encoding="utf-8",
    )


def test_list_messages_reads_eml_files(tmp_path: Path):
    inbox = tmp_path / "data" / "inbox" / "eml"
    inbox.mkdir(parents=True, exist_ok=True)
    _write_eml(inbox / "msg1.eml", subject="S1", body="B1")
    (inbox / "_skip.eml").write_text("bad", encoding="utf-8")

    connector = EmlConnector()
    msgs = connector.list_messages(tmp_path)
    assert len(msgs) == 1
    assert msgs[0].subject == "S1"
    assert "B1" in msgs[0].body


def test_list_messages_skips_invalid_files(tmp_path: Path):
    inbox = tmp_path / "data" / "inbox" / "eml"
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "bad.eml").write_bytes(b"\x00\x01\x02")

    connector = EmlConnector()
    msgs = connector.list_messages(tmp_path)
    assert msgs == []


def test_mark_processed_moves_file(tmp_path: Path):
    inbox = tmp_path / "data" / "inbox" / "eml"
    inbox.mkdir(parents=True, exist_ok=True)
    src = inbox / "msg1.eml"
    _write_eml(src)

    connector = EmlConnector()
    msg = connector.list_messages(tmp_path)[0]
    connector.mark_processed(msg, tmp_path)

    assert not src.exists()
    moved = inbox / "_processed" / "msg1.eml"
    assert moved.exists()
