# OpenAI GPT-5.4 Migration (DE)

## Ziel
Dieses Runbook migriert bestehende OpenAI-Aufrufe auf `gpt-5.4` mit stabilen Defaults.

## Empfohlener Zielzustand
1. API: `Responses API` statt `Chat Completions`.
2. Modell: `gpt-5.4`.
3. Steuerung:
   - `reasoning.effort`: `"none"` fuer schnell, `"medium"`/`"high"` fuer komplex.
   - `text.verbosity`: `"low" | "medium" | "high"`.
   - `max_output_tokens`: explizit setzen.

## Wichtige Kompatibilitaet
- `temperature`, `top_p`, `logprobs` nur mit `reasoning.effort: "none"` verwenden.
- Bei `reasoning.effort != "none"` diese Felder weglassen.

## Modell-Mapping
- `gpt-5.2` -> `gpt-5.4`
- `o3` -> `gpt-5.4` mit `reasoning.effort: "medium"` oder `"high"`
- `gpt-4.1` -> `gpt-5.4` mit `reasoning.effort: "none"`
- `o4-mini` oder `gpt-4.1-mini` -> `gpt-5-mini`

## Python Beispiel (Responses API)
```python
from openai import OpenAI

client = OpenAI()

resp = client.responses.create(
    model="gpt-5.4",
    reasoning={"effort": "none"},
    text={"verbosity": "low"},
    max_output_tokens=800,
    input=[
        {"role": "system", "content": "You are a precise assistant."},
        {"role": "user", "content": "Schreibe eine kurze Zusammenfassung."}
    ],
)

print(resp.output_text)
```

## cURL Beispiel (Responses API)
```bash
curl https://api.openai.com/v1/responses \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-5.4",
    "reasoning": { "effort": "none" },
    "text": { "verbosity": "low" },
    "max_output_tokens": 800,
    "input": [
      { "role": "system", "content": "You are a precise assistant." },
      { "role": "user", "content": "Schreibe eine kurze Zusammenfassung." }
    ]
  }'
```

## Schnellcheck nach Migration
1. Request geht an `/v1/responses`.
2. Modell ist `gpt-5.4`.
3. Keine verbotene Parameterkombination mit `reasoning.effort`.
4. Antwortlaenge kontrolliert ueber `max_output_tokens`.

