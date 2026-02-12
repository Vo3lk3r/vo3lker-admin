from __future__ import annotations

from youtube_factory.pipeline.batch_run import _extract_kv


def test_extract_kv_reads_expected_value() -> None:
    stdout = "run_id=20260212_125603\ndist=C:\\repo\\dist\\20260212_125603\nqa=PASS"
    assert _extract_kv(stdout, "run_id") == "20260212_125603"
    assert _extract_kv(stdout, "qa") == "PASS"


def test_extract_kv_returns_empty_for_missing_key() -> None:
    stdout = "foo=bar"
    assert _extract_kv(stdout, "run_id") == ""
