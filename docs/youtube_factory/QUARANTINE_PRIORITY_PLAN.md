# Quarantine Priority Plan

## Ausgangslage (aus `output/autopilot/quarantine_triage.json`)
- `quarantine_runs: 30`
- `top_failed_check: editing_ok`
- Root causes:
  - `provider_mismatch` (dominant)
  - `editing_ok`

## Prioritaet 1 (sofort)
1. Canaries/Batches mit `--transcript-provider auto` statt hart `whisper`.
2. STT Low-Quality Detection erzwingen:
   - bei unbrauchbaren Vosk-Segmenten direkt `fallback_script_timing`.
3. QA-Failcodes je Run in Recovery-Loop als Feature-Flag schreiben.

## Prioritaet 2 (kurzfristig)
1. Caption segmentation tuning:
   - max segment sec weiter reduzieren (8.0 -> 6.5 testweise).
2. Editing rhythm in QA dynamisch nach Dauerfenster glätten.
3. Quarantine-Runs mit `provider_mismatch` getrennt reporten.

## Prioritaet 3 (mittelfristig)
1. Whisper modell lokal stabil provisionieren.
2. Provider health score in Daily Digest integrieren.
3. Recovery-Automation: auto-approve final-cut nur fuer non-policy issues.

## DoD
- `provider_mismatch` Anteil < 25% der letzten 30 Quarantine-Runs.
- `editing_ok` Failrate in Quarantine < 30%.
- 3 konsekutive `daily` Runs mit `status=ok`.
