from __future__ import annotations

import math
from pathlib import Path

import hypothesis.strategies as st
from hypothesis import HealthCheck, given, settings

from eval.evaluators.semantic_quality import SemanticQualityEvaluator
from src.compliance_snapshot import _load_ssot_changes_from_digest_manifest


def _within_0_1(value: float) -> bool:
    return 0.0 <= value <= 1.0 and not math.isnan(value)


@given(
    exit_code=st.integers(min_value=-5, max_value=5),
    status=st.text(alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\n\r"), max_size=16),
    output_sample=st.one_of(st.none(), st.text(max_size=128)),
)
def test_semantic_quality_fallback_is_bounded(exit_code: int, status: str, output_sample: str | None) -> None:
    """Fallback scoring must always yield bounded scores in [0,1] without exceptions."""
    evaluator = SemanticQualityEvaluator()
    evaluator.client = None  # force fallback path

    scores = evaluator._score_fallback(exit_code=exit_code, status=status, output_sample=output_sample)

    assert _within_0_1(scores.get("completeness", 0.0))
    assert _within_0_1(scores.get("clarity", 0.0))
    assert _within_0_1(scores.get("overall_score", 0.0))
    assert isinstance(scores.get("reason", ""), str)


@given(
    exit_code=st.integers(min_value=-2, max_value=5),
    status=st.sampled_from(
        ["success", "partial", "failed", ""],
    ),
    output_sample=st.one_of(st.none(), st.text(max_size=64)),
    error_category=st.sampled_from(
        ["CONFIG", "VALIDATION", "INTEGRITY", "RUNTIME", "COMPLIANCE", "IO", "STATE", "UNKNOWN"]
    ),
)
def test_error_category_adjustment_is_stable(
    exit_code: int, status: str, output_sample: str | None, error_category: str
) -> None:
    """Category adjustments must keep scores bounded and monotonic adjustments must not blow up."""
    evaluator = SemanticQualityEvaluator()
    evaluator.client = None

    base = evaluator._score_fallback(exit_code=exit_code, status=status, output_sample=output_sample)
    adjusted = evaluator._apply_error_category_scoring(base, error_category, exit_code)

    assert _within_0_1(adjusted.get("completeness", 0.0))
    assert _within_0_1(adjusted.get("clarity", 0.0))
    assert _within_0_1(adjusted.get("overall_score", 0.0))

    # Ensure reason string remains string
    assert isinstance(adjusted.get("reason", base.get("reason", "")), str)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(raw=st.text(max_size=512))
def test_digest_manifest_loader_handles_garbage(raw: str, tmp_path: Path) -> None:
    """Compliance digest manifest loader must not crash on malformed JSON; returns list or empty."""
    mf = tmp_path / "digest.manifest.json"
    mf.write_text(raw, encoding="utf-8")

    res = _load_ssot_changes_from_digest_manifest(mf)

    assert isinstance(res, list)
    # Elements, if any, should be dicts of strings
    for item in res:
        assert isinstance(item, dict)
        for k, v in item.items():
            assert isinstance(k, str)
            assert isinstance(v, str)
