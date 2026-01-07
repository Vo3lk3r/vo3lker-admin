from __future__ import annotations

from pathlib import Path

from promptops.validator import validate_prompts_file


def test_valid_prompts(tmp_path: Path) -> None:
    data = {
        "version": "1.0",
        "prompts": [
            {"id": "a", "name": "A", "text": "Hi"},
            {"id": "b", "name": "B", "text": "Hello", "tags": ["x"]},
        ],
    }
    p = tmp_path / "prompts.json"
    p.write_text(str(data).replace("'", '"'), encoding="utf-8")
    result = validate_prompts_file(p)
    assert result.ok
    assert not result.errors


def test_duplicate_ids(tmp_path: Path) -> None:
    data = {
        "prompts": [
            {"id": "dup", "name": "One", "text": "a"},
            {"id": "dup", "name": "Two", "text": "b"},
        ]
    }
    p = tmp_path / "prompts.json"
    p.write_text(str(data).replace("'", '"'), encoding="utf-8")
    result = validate_prompts_file(p)
    assert not result.ok
    assert any("duplicate id" in e for e in result.errors)


def test_missing_required_field(tmp_path: Path) -> None:
    data = {"prompts": [{"id": "x", "text": "no name"}]}
    p = tmp_path / "prompts.json"
    p.write_text(str(data).replace("'", '"'), encoding="utf-8")
    result = validate_prompts_file(p)
    assert not result.ok
    assert any("name" in e for e in result.errors)
