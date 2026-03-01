# VO3LK3R_AUTOMATION_STARTER (DE)

Dieses Starter-Paket liefert dir eine **konkrete Grundintegration**:

**Telegram → n8n → Laptop (Broker) → Ergebnis → Telegram**  
inkl. **Sicherheits-Gates** und **STATEPACK (Context Recovery)**.

## Was ist drin?

- `broker/app.py` — Lokaler HTTP-Broker (FastAPI) als Ausführungs-Engine auf deinem Laptop.
- `broker/run.ps1` — Start-Skript (Windows PowerShell).
- `docs/ARCHITECTURE_DE.md` — Ziel-Architektur (kurz & eindeutig).
- `docs/SECURITY_GATES_DE.md` — Sicherheitsregeln (keine Secrets in Prompts/Logs).
- `docs/STATEPACK_TEMPLATE_DE.md` — STATEPACK-Vorlage (Context Recovery Pflicht).
- `schemas/statepack.schema.json` — JSON-Schema (für Validierung).
- `n8n/WORKFLOW_OUTLINES_DE.md` — 3 Workflow-Blueprints (Nodes + Datenfluss).
- `prompts/router_prompt.en.txt` — Router-Prompt (EN, für OpenAI Tool/Function Calling).

## Minimal-Setup (10–20 Minuten)

1) Python venv (optional, aber empfohlen)
- `python -m venv .venv`
- `.\.venv\Scripts\activate`
- `pip install fastapi uvicorn pydantic`

2) Broker starten
- `powershell -ExecutionPolicy Bypass -File broker\run.ps1`

3) n8n Workflow
- Webhook Trigger → HTTP Request (Broker) → Telegram Send Message

4) Exponieren (optional)
- Nur Tailnet intern: Tailscale Serve
- Öffentlich (Webhook-Provider): Tailscale Funnel (opt-in)

> WICHTIG: Keine Secrets in Dateien/Prompts. Nutze OS-Vault/Secret Manager.
