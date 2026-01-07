# Vo3lk3r MCP Meta-Governor Server (v1.0, 2026-01-07)

## What this is
A remote **MCP server** that exposes Vo3lk3r **Meta-Governor** capabilities as tools so ChatGPT (Developer Mode) or other MCP clients can run:
- classification
- routing
- review gate decision
- audit trail

MCP is an open protocol (JSON-RPC over stdio / HTTP) that lets models discover and call tools in a standardized way.

## 1) Install (Windows)
```powershell
cd C:\Users\volke\Vo3lk3r\mcp\vo3lkr_mcp_meta_governor_server
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
notepad .env
```

## 2) Run locally (HTTP / Streamable)
```powershell
.\.venv\Scripts\Activate.ps1
python .\src\server.py
```

Server endpoint (default):
- `http://127.0.0.1:7331/mcp`

## 3) Make it reachable by ChatGPT (public URL)
ChatGPT Developer Mode needs a **remote** URL reachable from the Internet.
Use a tunnel (Cloudflare Tunnel or ngrok), e.g.:
- Cloudflare Tunnel: expose `http://127.0.0.1:7331`
- Result: `https://<subdomain>.trycloudflare.com/mcp`

## 4) Connect in ChatGPT (Developer mode)
OpenAI docs path:
- Settings → Apps → Advanced settings → Developer mode → **Create app** for your MCP server.

Use:
- Protocol: **streaming HTTP** (recommended)
- URL: `https://<your-public-domain>/mcp`

## 5) Safe usage pattern
This server defaults to **NO WRITES**.
- Read-only tools are safe by default.
- To allow writing outputs (files), set `VO3LKR_ALLOW_WRITES=1`.
- Even with writes enabled, paths are restricted to within `VO3LKR_ROOT`.

## 6) Tools exposed
- `vo3lkr_health`
- `governor_run` (classification + routing + gate + audit; returns files/summary)
- `governor_classify`
- `governor_gate`
- `audit_tail`

## 7) Example prompt in ChatGPT (Developer mode)
> Use the “Vo3lk3r” app. Call `governor_run` with:
> - case_id: "2026-01-07__BEHOERDEN__Jobcenter__Anhoerung__v1"
> - request: "Jobcenter Anhörung beantworten"
> - flags: {"deadline_present": true, "legal_document": true}
> - asset_paths: ["00_INTAKE/2026-01-07__BEHOERDEN__Jobcenter__...pdf"]
> Return the gate decision and the review package path.

