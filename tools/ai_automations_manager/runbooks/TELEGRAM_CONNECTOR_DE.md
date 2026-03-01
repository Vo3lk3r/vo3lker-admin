# Runbook – Telegram Connector (DE, optional)

## Ziel
Bei Fehlern Benachrichtigung aufs Handy.

## Minimal
- Telegram Bot Token (nur lokal in `.env.local`)
- Chat-ID (nur lokal)
- Manager sendet nur:
  - "Task X failed: <short>"
  - "Recovered"

## Sicherheit
- Keine Logs/Dateien automatisch senden.
- Nur kurze Statusmeldungen.
- Später: "send-on-demand" via Command.
