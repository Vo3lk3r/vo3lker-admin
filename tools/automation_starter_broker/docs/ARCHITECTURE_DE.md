# Architektur (DE)

## Ziel
Ein **zuverlässiger** und **sicherer** Automations-Loop:

**Telegram (UI) → n8n (Orchestrator) → Laptop Broker (Execution) → Ergebnis → Telegram**  
Dazu: **STATEPACK** als Speicherformat für Context Recovery.

## Komponenten

### 1) Telegram Bot (UI)
- Du schreibst Kommandos/Fragen an den Bot.
- Bot postet Ergebnisse (Kurzfassung + Link/Datei).

### 2) n8n (Orchestrator)
- Triggers: Telegram, GitHub Webhooks, Zeitplan (Cron), Webhook.
- Router: Intent-Analyse, Job-Queue, Retry, Rate-Limits.
- Actions: HTTP Call zum Laptop Broker, Telegram send, GitHub API, etc.

### 3) Laptop Broker (Execution Engine)
- Läuft lokal (FastAPI).
- Nimmt Jobs an, führt Skripte/Scans aus, schreibt Reports.
- Gibt nur **sanitisierte** Outputs zurück (keine Secrets).

### 4) Tailscale Serve/Funnel (Transport)
- Serve: nur Tailnet intern.
- Funnel: öffentlicher HTTPS-Eingang → leitet auf deinen Laptop weiter (opt-in).

## Datenformate

- Job Request: JSON (intent, args, correlation_id)
- Result: JSON (status, summary_de, artifacts[])
- Context Recovery: `STATEPACK.md` + optional `statepack.json`
