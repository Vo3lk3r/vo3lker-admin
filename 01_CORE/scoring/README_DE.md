# VO3LK3R Title Scorer

Der Title Scorer bewertet deutsche Titel deterministisch (0-100) ohne Netzwerkzugriff.

## Regeln

- `clarity`: relevantes Keyword frueh im Titel.
- `curiosity_gap`: Frage/Kontrast (z. B. `?`, `vs`, `aber`, `statt`).
- `specificity`: Zahlen oder konkrete Versprechen (`7 Schritte`, `30 Minuten`, `Checkliste`).
- `length_sweet_spot`: Zielbereich 30-70 Zeichen.
- `language_german`: einfacher DE-Heuristikcheck.
- `banned_patterns`: clickbait-extreme Muster fuehren zu starker Abwertung.

## Eingabe

- `titles.json` im Format `{ "titles": ["...", "..."] }`
- alternativ eine reine JSON-Liste `[...]`

## Ausgabe

`ranked_titles.json` mit:

- `title`
- `score`
- `reasons[]`
- `suggested_improvement`

## Nutzung

```powershell
pwsh -File 05_SCRIPTS\vo3lkr_score_titles.ps1 -InputPath 04_OUTPUT\pipeline_runs\RUN-YYYYMMDD-HHMM\titles.json
```

Optional:

```powershell
pwsh -File 05_SCRIPTS\vo3lkr_score_titles.ps1 -InputPath <titles.json> -OutputPath <ranked_titles.json>
```
