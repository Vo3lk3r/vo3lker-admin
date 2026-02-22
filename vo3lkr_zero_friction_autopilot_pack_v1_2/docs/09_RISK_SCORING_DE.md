# Risk‑Scoring 0–100 (DE)

## Zweck
A/B/C bleibt die Hauptlogik. Score macht Entscheidungen **feiner**, ohne Technik.

## Mapping (Default)
- 0–24  = A
- 25–59 = B
- 60–100= C

## Score‑Bausteine (additiv)
- +60: Veröffentlichung/Upload/Post
- +60: Geld/Payment/Subscription
- +60: Behördenversand (final)
- +50: Secrets/Token/.env betroffen
- +40: irreversible Operation (delete/force)
- +20: externe Datenweitergabe (Share/Sync)
- +10: viele Änderungen (>10) in kurzer Zeit
- +10: Security‑relevante Dateien betroffen

## Default bei Unklarheit
Score **hoch** ansetzen (konservativ).
