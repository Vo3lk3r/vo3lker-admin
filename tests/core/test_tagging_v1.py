from __future__ import annotations

from pathlib import Path

from src.connectors.tagging_v1 import parse_tagging_spec_v1


def test_parse_tagging_v1_handles_non_string_text():
    parsed = parse_tagging_spec_v1(text=None, source_path=Path("x.txt"))
    assert parsed.header == {}
    assert parsed.body == ""
    assert parsed.tags_raw == ()


def test_parse_tagging_v1_normalizes_and_deduplicates_tags():
    parsed = parse_tagging_spec_v1(
        text="FROM: user\nTAGS: a, b, a, , c\n\nHello",
        source_path=Path("x.txt"),
    )
    assert parsed.header["FROM"] == "user"
    assert parsed.tags_raw == ("a", "b", "c")
    assert parsed.body == "Hello"


def test_parse_tagging_v1_treats_non_header_line_as_body():
    parsed = parse_tagging_spec_v1(
        text="SUBJECT: test\nThis is body line\nMore",
        source_path=Path("x.txt"),
    )
    assert parsed.header["SUBJECT"] == "test"
    assert parsed.body == "This is body line\nMore"
