from __future__ import annotations

from pathlib import Path

from promptops.packer import build_markdown, pack_prompts


def test_build_markdown_includes_table() -> None:
    payload = {
        "prompts": [
            {"id": "x", "name": "Test", "text": "Hello", "tags": ["a"]},
        ]
    }
    md = build_markdown(payload)
    assert "| id | name | tags |" in md
    assert "Test" in md


def test_pack_prompts_creates_outputs(tmp_path: Path) -> None:
    prompts = {
        "prompts": [
            {"id": "x", "name": "Test", "text": "Hello"},
        ]
    }
    p = tmp_path / "prompts.json"
    p.write_text(str(prompts).replace("'", '"'), encoding="utf-8")

    res = pack_prompts(p, tmp_path)
    assert res.markdown_path.exists()
    assert res.zip_path.exists()
    assert res.validation.ok
