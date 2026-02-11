# Assumptions (MVP)

1. Offline-first has priority over natural-sounding neural TTS for MVP stability.
2. LUFS is approximated via RMS/dBFS proxy in MVP QA.
3. Motion-text-first visuals are acceptable fallback when no B-roll is present.
4. `moviepy` + its local ffmpeg backend are available in the active `.venv`.
5. DoD requires output contract completeness first; stylistic refinement is phase 2.
