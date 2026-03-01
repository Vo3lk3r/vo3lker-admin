# SECURITY_GATES (DE)

## Grundregel
**Nie Secrets ausgeben. Nie Secrets in Prompts. Nie Secrets in Logs.**
Nur **Key-Namen**, **IDs**, **letzte 4 Zeichen**, oder **Hash-Fingerprints**.

## Gate-Set (Pflicht)

### Gate 1 — Prompt Hygiene
- Prompts enthalten **nur** Variablen-Namen: `OPENAI_API_KEY`, `YOUTUBE_REFRESH_TOKEN`, etc.
- Keine echten Werte, keine Screenshots mit Keys.

### Gate 2 — Output Redaction
- Broker redigiert automatisch:
  - alles was wie Token/Key aussieht (Regex + Entropie-Heuristik)
  - `.env`, `*.key`, `*.pem`, `id_rsa`, `token`, `secret` Inhalte
- Ergebnis-Reports enthalten:
  - Fundstellen (Datei + Zeile)
  - Klassifikation
  - Fingerprint (SHA256 gekürzt)
  - Handlungsempfehlung

### Gate 3 — Netzwerk-Gate (Default OFF)
- Jobs laufen standardmäßig **ohne Netzwerk** (falls möglich).
- Netzwerk nur, wenn:
  - Job explizit `network=ON` hat
  - Ziel-Domain auf Allowlist steht

### Gate 4 — Allowlist
- Erlaubte Ziele: `api.openai.com`, `developers.google.com` / `googleapis.com`, `github.com`, `api.telegram.org`, `tailscale.com` (nach Bedarf).
- Alles andere: BLOCK.

### Gate 5 — Audit Trail
- Jeder Job schreibt:
  - `logs/automation/YYYY-MM-DD/job_<id>.json`
  - `STATEPACK.md` Update
- Keine Secrets in Logs.

## Notfall
- Panic Button: Broker stoppt alle Jobs, wenn Secret-Leak erkannt wird.
