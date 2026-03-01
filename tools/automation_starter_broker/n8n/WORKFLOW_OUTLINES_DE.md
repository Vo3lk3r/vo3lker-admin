# n8n WORKFLOW BLUEPRINTS (DE)

## Workflow 1 — GitHub → Telegram (nur Failures + Daily Digest)

**Trigger A:** GitHub Webhook (workflow_run)  
**Trigger B:** Cron (täglich 19:00)

**Nodes:**
1) Webhook Trigger (GitHub)
2) IF (status == failure OR conclusion != success)
3) Telegram → Send Message (Kurztext)
4) (optional) Store in Data Store (für Tagesdigest)

**Digest-Flow:**
1) Cron Trigger
2) Read stored events
3) Telegram → Send Message (Zusammenfassung)
4) Clear store

## Workflow 2 — Secrets Inventory + Key Health (Laptop Scan)

**Trigger:** Cron (z.B. täglich 03:30) oder Telegram Command `/secrets`

**Nodes:**
1) Telegram Trigger (optional) / Cron Trigger
2) HTTP Request → Laptop Broker: POST /jobs/secrets-audit
3) Telegram Send Message (Summary)
4) (optional) Telegram Send Document (Report als Datei-Link)

## Workflow 3 — Context Recovery (STATEPACK Update)

**Trigger:** Telegram Trigger (jede Nachricht)

**Nodes:**
1) Telegram Trigger
2) OpenAI (Function Calling / tool calling Router)
3) HTTP Request → Laptop Broker: POST /jobs/statepack-update
4) Telegram Send Message (Kurzfassung + Nächste Schritte)
