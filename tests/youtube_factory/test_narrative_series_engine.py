from __future__ import annotations

from tools.youtube_narrative_series_engine import _analyze_script


def test_analyze_script_detects_complete_arc() -> None:
    script = (
        "Warum scheitern so viele Systeme?\n"
        "Heute schauen wir auf das Problem und den Kontext.\n"
        "Die Loesung ist ein klarer Schritt-fuer-Schritt Prozess.\n"
        "So geht es in der Praxis wirklich.\n"
        "Klick auf den Link fuer den naechsten Schritt."
    )
    out = _analyze_script(script)
    assert out["narrative_ok"] is True
    assert out["hook_ok"] is True
    assert out["cta_ok"] is True

