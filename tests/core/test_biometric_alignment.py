from __future__ import annotations

from types import SimpleNamespace

from src.utils.biometric_alignment import BiometricAlignment


class _FakeMemory:
    def __init__(self, feedback):
        self.feedback = feedback

    def search(self, **_kwargs):
        return self.feedback


def test_load_profile_handles_non_list_feedback():
    align = BiometricAlignment(memory_manager=_FakeMemory("bad"))
    assert align._user_profile["coding_style"] == "standard"
    assert align._user_profile["tone"] == "professional"


def test_load_profile_extracts_preferences_from_content():
    feedback = [
        SimpleNamespace(content="Please keep it short and casual."),
        SimpleNamespace(content=None),
    ]
    align = BiometricAlignment(memory_manager=_FakeMemory(feedback))
    assert align._user_profile["coding_style"] == "terse"
    assert align._user_profile["tone"] == "casual"


def test_align_prompt_uses_safe_defaults_for_missing_profile_keys():
    align = BiometricAlignment(memory_manager=_FakeMemory([]))
    align._user_profile = {}
    out = align.align_prompt(None)  # type: ignore[arg-type]
    assert "Use a professional tone." in out
