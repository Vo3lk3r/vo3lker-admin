from __future__ import annotations

from youtube_factory.transcription import engine as transcription_engine
from youtube_factory.transcription.engine import transcribe_audio


def test_transcribe_audio_fallback_mode(tmp_path) -> None:
    wav = tmp_path / "voice.wav"
    wav.write_bytes(b"RIFFxxxxWAVEfmt ")
    out = transcribe_audio(wav, script_hint="Das ist ein Test. Noch ein Satz.", total_duration_sec=4.0, provider="none")
    assert out["used_fallback"] is True
    assert out["mode"] == "fallback_script_timing"
    assert out["segments"]
    assert "test" in str(out["transcript_text"]).lower()


def test_transcribe_audio_low_quality_stt_forces_fallback(monkeypatch, tmp_path) -> None:
    wav = tmp_path / "voice.wav"
    wav.write_bytes(b"RIFFxxxxWAVEfmt ")

    def _fake_vosk(_audio_path):
        return ([{"start": 0.0, "end": 23.0, "text": "d"}, {"start": 23.0, "end": 46.0, "text": "u"}], None)

    def _fake_whisper(_audio_path):
        return ([], "whisper_model_missing")

    monkeypatch.setattr(transcription_engine, "_try_vosk", _fake_vosk)
    monkeypatch.setattr(transcription_engine, "_try_whisper", _fake_whisper)

    out = transcribe_audio(
        wav,
        script_hint="Dies ist ein valider Skriptfallback fuer die Untertitel.",
        total_duration_sec=46.0,
        provider="vosk",
    )
    assert out["used_fallback"] is True
    assert out["mode"] == "fallback_script_timing"
    assert "vosk:stt_low_quality" in list(out.get("errors", []))


def test_fallback_segments_capped_to_6_5_sec(tmp_path) -> None:
    wav = tmp_path / "voice.wav"
    wav.write_bytes(b"RIFFxxxxWAVEfmt ")
    script = " ".join(["Dies ist ein laengerer Satz fuer Untertitel."] * 20)
    out = transcribe_audio(wav, script_hint=script, total_duration_sec=52.0, provider="none")
    assert out["mode"] == "fallback_script_timing"
    segments = list(out.get("segments", []))
    assert segments
    max_seg = max(float(s["end"]) - float(s["start"]) for s in segments)
    assert max_seg <= 6.6
