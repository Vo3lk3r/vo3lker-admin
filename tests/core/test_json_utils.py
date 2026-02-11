from __future__ import annotations

from src.utils.json_utils import parse_json_robustly


def test_parse_json_robustly_handles_markdown_and_comments():
    text = """```json
    {
      // comment
      "a": 1,
      "b": [1, 2,],
    }
    ```"""
    out = parse_json_robustly(text)
    assert isinstance(out, dict)
    assert out["a"] == 1
    assert out["b"] == [1, 2]


def test_parse_json_robustly_supports_single_quotes_and_arrays():
    text = "noise before [{'x': 'y'}, {'z': 1}] trailing"
    out = parse_json_robustly(text)
    assert isinstance(out, list)
    assert out[0]["x"] == "y"
    assert out[1]["z"] == 1


def test_parse_json_robustly_rejects_scalars_and_empty_inputs():
    assert parse_json_robustly("42") is None
    assert parse_json_robustly(None) is None
    assert parse_json_robustly("   ") is None


def test_parse_json_robustly_handles_non_string_input():
    out = parse_json_robustly({"a": 1})
    assert out == {"a": 1}
