from __future__ import annotations

from pathlib import Path

from youtube_factory.tts import engine as tts_engine


def test_resolve_tts_provider_auto_falls_back(monkeypatch) -> None:
    monkeypatch.setattr(tts_engine, "_is_pyttsx3_available", lambda: False)
    assert tts_engine.resolve_tts_provider("auto") == "offline_synth"


def test_resolve_tts_provider_auto_uses_pyttsx3(monkeypatch) -> None:
    monkeypatch.setattr(tts_engine, "_is_pyttsx3_available", lambda: True)
    assert tts_engine.resolve_tts_provider("auto") == "pyttsx3"


def test_synthesize_voice_pyttsx3_fallback_to_synth(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(tts_engine, "_is_pyttsx3_available", lambda: True)
    monkeypatch.setattr(tts_engine, "_try_pyttsx3", lambda script, out_path, preset: False)
    out = tmp_path / "voice.wav"
    result = tts_engine.synthesize_voice("Kurz und klar.", out, provider="pyttsx3")
    assert out.exists()
    assert result.provider == "offline_synth"
    assert result.duration_sec > 0
