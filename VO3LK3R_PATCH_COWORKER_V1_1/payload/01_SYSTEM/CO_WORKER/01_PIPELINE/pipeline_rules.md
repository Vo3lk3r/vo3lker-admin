# Pipeline-Regeln (bindend)

## Stage-Definitionen
- IDEA: Rohidee, nur Erfassung
- RESEARCHED: Markt/Preise/Konkurrenz/Quellen vorhanden
- CALCULATED: Score+Ampel+Forecast vorhanden
- PREPARED: Struktur/Skeleton/Assets vorbereitet
- READY_FOR_APPROVAL: Entscheiderpaket vollständig
- ARCHIVED: verworfen/pausiert

## Forward-Rule
Ein Stage-Forward ist nur erlaubt, wenn:
- Research vollständig
- Ampel grün
- Charta-konform
- Risiko nicht HIGH

## Output-Pflicht pro Stage
- RESEARCHED: research_sheet.md + sources.md
- CALCULATED: decision_sheet.md + forecast.json
- PREPARED: product_brief.md + skeleton/*
- READY_FOR_APPROVAL: approval_pack/*
