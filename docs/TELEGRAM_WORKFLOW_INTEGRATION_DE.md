# Telegram -> Workflow -> Laptop -> Ergebnis (vo3lkr)
Stand: 2026-02-25

## 1) Capability-Check (immer zuerst)
### A) Sofort in ChatGPT moeglich
- Use-Case-Design, Prompt-Design, Risikoanalyse, SOPs, Runbooks, Checklisten.
- Datenfluss-Design und JSON/YAML-Templates.
- Context-Recovery-Vorlagen (`STATEPACK`, Incident-Summary, Next-Steps).

### B) Braucht n8n (oder aehnlichen Flow-Runner)
- Telegram Trigger (Webhook/Polling), Routing nach Commands.
- Multi-Step Workflows mit Retry, Dead-Letter, Rate-Limits.
- Integrationen in externe APIs (CRM, Sheets, Notion, etc.).

### C) Braucht Code im Repo (Python/PowerShell)
- Lokale Ausfuehrung auf dem Laptop (`vo3lkr.ps1`, `tools/*`, `scripts/*`).
- Harte Guardrails (Allowlist, Kill-Switch, Decision Ledger Enforcement).
- Lokale Artefakt-Erzeugung (Reports, Manifests, Statepacks).

## 2) Drei konkrete Use-Cases
### Use-Case 1: Telegram Health Ping -> Laptop Self-Check -> kurze Antwort
Ziel:
- Per Telegram den technischen Zustand abrufen, ohne sensible Daten zu senden.

Setup:
1. `.env.local` setzen: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
2. Telegram Supervisor starten:
   - `pwsh ./scripts/supervisor-telegram.ps1`
3. Health-Workflow lokal:
   - `pwsh ./scripts/health_report.ps1`
4. Optional im Manager zyklisch:
   - `pwsh ./vo3lkr.ps1 automations-manager-once`

Datenfluss:
- Telegram Command -> Telegram Entrypoint -> lokaler Check (`health_report.ps1`) -> kurze Statusmeldung.

Ergebnis:
- Mobil nur Status-Text (OK/WARN/FAIL), keine Secrets, keine Dateianhaenge.

---

### Use-Case 2: Telegram "verify now" -> vo3lkr Verify -> Gate-Ergebnis
Ziel:
- Einen kontrollierten Verify-Lauf remote anstossen und Ergebnis am Handy sehen.

Setup:
1. Telegram Command `/verify_now` auf lokalen Trigger mappen (Telegram Script/Handler).
2. Verify ausfuehren:
   - `pwsh ./vo3lkr.ps1 verify -CI -SkipStatepack`
3. Gate-Status abfragen:
   - `pwsh ./vo3lkr.ps1 automations-manager:snapshot`
4. Ergebnis als Kurzmeldung zurueck:
   - `pass/fail`, Step mit Fehler, naechste Aktion.

Datenfluss:
- Telegram Command -> lokaler Runner -> `vo3lkr verify` -> `AUTOMATIONS_MANAGER_GATE.json` -> Telegram Summary.

Ergebnis:
- Schnelle Freigabe-Entscheidung unterwegs, Detailanalyse spaeter am Laptop.

---

### Use-Case 3: Telegram "autopilot run" -> sicherer Lauf -> Statepack + Recovery
Ziel:
- Vollen Lauf remote starten, aber mit Kill-Switch und Governance-Gates.

Setup:
1. Sicherheitsvorbedingungen:
   - `AUTOPILOT_OFF` nicht gesetzt, oder bewusst `AUTOPILOT_OFF=1` fuer Safe-Mode.
   - C-Klasse-Entscheidung vor kritischen Schritten loggen:
   - `python tools/decision_log_append.py --decision "..." --risk_level "MED" --reason "..." --evidence "docs/..."`
2. Autopilot starten:
   - `pwsh ./vo3lkr.ps1 autopilot -Verify -Statepack -SkipDaily`
3. Ausgabepfade pruefen:
   - `output/`, `exports/VO3LK3R_STATEPACK_*.zip`, `logs/`.
4. Telegram nur mit Status versorgen:
   - Run-ID, Exit-Code, Statepack-Pfad (ohne Inhalte).

Datenfluss:
- Telegram Command -> lokaler Autopilot -> Verify/Gates -> Statepack ZIP -> Telegram Result Pointer.

Ergebnis:
- Remote steuerbar, lokal nachvollziehbar, Recovery-faehig.

## 3) Sicherheits-Gates (verbindlich)
- Keine Secrets in Prompts, Logs, Chat, YAML, Git-Commits.
- Nur Key-Namen kommunizieren (z. B. `TELEGRAM_BOT_TOKEN`, nie der Wert).
- Kill-Switch aktiv nutzbar halten: `AUTOPILOT_OFF=1`.
- Allowlist strikt halten (`allowlist_bases` in `tools/ai_automations_manager/config/automations.yaml`).
- C-Klasse-Entscheidungen immer ins Ledger (`governance/decisions.jsonl`) vor Ausfuehrung.
- Telegram nur als Control-Plane: kurze Statusmeldungen, keine Rohdaten.

## 4) Profiversion (Checkliste, Architektur, Templates)
### Checkliste
- [ ] `.env.local` vorhanden und nicht versioniert.
- [ ] Telegram Supervisor laeuft stabil.
- [ ] `vo3lkr.ps1 verify` lokal gruen.
- [ ] Automations-Manager Gate lauffaehig.
- [ ] Decision Ledger Enforcement aktiv.
- [ ] Statepack-Erzeugung getestet.

### Architektur (kompakt)
- Inbound:
  - Telegram Bot -> Command Parser.
- Control:
  - Local Orchestrator (`vo3lkr.ps1`) + `tools/ai_automations_manager`.
- Execution:
  - Verify/Autopilot/Health/Compliance.
- Governance:
  - Quality Gate + Automations Gate + Decision Ledger.
- Recovery:
  - `STATEPACK.md` + `exports/VO3LK3R_STATEPACK_*.zip`.

### Template: Telegram Command Mapping (Pseudo)
```text
/health         -> pwsh ./scripts/health_report.ps1
/verify_now     -> pwsh ./vo3lkr.ps1 verify -CI -SkipStatepack
/autopilot_now  -> pwsh ./vo3lkr.ps1 autopilot -Verify -Statepack -SkipDaily
/gate_status    -> pwsh ./vo3lkr.ps1 automations-manager:snapshot
/snapshot       -> pwsh ./tools/make_repo_root_zip.ps1 -OutDir exports -Prefix VO3LK3R_STATEPACK
```

### Template: sichere Telegram Antwort
```text
RUN_ID: <uuid>
FLOW: verify
STATUS: PASS|FAIL
NEXT: check output/VERIFY_SUMMARY.json
```

## 5) Konkrete Integration im Repo (implementiert)
Neue lokale Control-Plane:
- `src/connectors/telegram_control_plane.py`
- `scripts/telegram_control_plane_service.py` (Datei-Inbox Service fuer Supervisor-Betrieb)
- `scripts/telegram_bot_bridge.py` (echte Telegram API Polling Bridge)

Unterstuetzte Commands:
- `/health`, `/gate_status`, `/verify_now`, `/autopilot_now`, `/snapshot`, `/secrets_status`

Harte Gates in der Implementierung:
- Chat-ID Allowlist via `TELEGRAM_ALLOW_CHAT_IDS` (comma-separated).
- Kill-Switch: `AUTOPILOT_OFF=1` blockiert `/autopilot_now`.
- Action-Allowlist: nur feste Command-Mappings, keine freien Shell-Inputs.

Service-Variablen:
- `TELEGRAM_ALLOW_CHAT_IDS` (Pflicht fuer Verarbeitung)
- `TELEGRAM_EXECUTE` (`1`/`true` = echte Command-Ausfuehrung, sonst Dry-Run)
- `TELEGRAM_ENTRYPOINT` (optional: expliziter Entrypoint fuer `supervisor-telegram.ps1`)
- `TELEGRAM_BOT_TOKEN` (Pflicht fuer Live-Bot-Bridge)
- `SECRETS_AUDIT_STATUS_PATH` (optional: expliziter Pfad auf `*__secrets_status.json`)
- `SECRETS_GATE_ENFORCE` (`1` = blockiert `/verify_now` und `/autopilot_now` bei Secret-Status FAIL/UNKNOWN)

Beispiel (Dry-Run):
```powershell
python -m src.connectors.telegram_control_plane --chat-id 123456 --text "/verify_now"
```

Beispiel (Ausfuehrung):
```powershell
python -m src.connectors.telegram_control_plane --chat-id 123456 --text "/verify_now" --execute
```

Supervisor-Start (Service):
```powershell
pwsh ./scripts/supervisor-telegram.ps1
```

Live-Bot-Bridge (direkt):
```powershell
python scripts/telegram_bot_bridge.py --once
python scripts/telegram_bot_bridge.py
```

Entrypoint-Auswahl im Supervisor:
- Wenn `TELEGRAM_ENTRYPOINT` gesetzt ist: dieser Pfad.
- Sonst, wenn `TELEGRAM_BOT_TOKEN` gesetzt ist: `scripts/telegram_bot_bridge.py`.
- Sonst Fallback: `scripts/telegram_control_plane_service.py`.

## 6) Secret-Vault / Secret-Audit Anbindung
Von dir bereitgestellte Zielstruktur:
- `C:\Users\volke\Vo3lk3r\01_SYSTEM\vault\`
- `C:\Users\volke\Vo3lk3r\01_SYSTEM\security\secrets_audit\reports\*__secrets_status.json`

Repo-Setup (jetzt vorhanden):
- `01_SYSTEM/security/secrets_audit/patterns.json`
- `01_SYSTEM/security/secrets_audit/scan_secrets.py`
- `01_SYSTEM/security/secrets_audit/scan_secrets.ps1`
- `01_SYSTEM/security/secrets_audit/test_secrets.py`
- `01_SYSTEM/security/secrets_audit/check_secrets_live.py`
- `01_SYSTEM/security/secrets_audit/check_secrets_live.ps1`
- `01_SYSTEM/security/secrets_audit/secrets_audit_daily.ps1`

Nutzung in der Control-Plane:
- `/secrets_status` liest den neuesten Statusreport und gibt nur kompakten Status aus.
- Bei `SECRETS_GATE_ENFORCE=1` werden aktive Commands (`/verify_now`, `/autopilot_now`) blockiert, wenn:
- Report fehlt (UNKNOWN),
- Report-JSON ungültig ist,
- Status auf FAIL/CRITICAL/ERROR steht,
- oder Findings > 0 sind.

Scanner ausfuehren:
```powershell
pwsh ./01_SYSTEM/security/secrets_audit/scan_secrets.ps1
```

Live-Secret-Health (nur Env-basierte Keys, keine Ausgabe von Secret-Werten):
```powershell
pwsh ./01_SYSTEM/security/secrets_audit/check_secrets_live.ps1
```

Hinweis:
- In restriktiven Umgebungen ohne Internetzugriff sind `URLError`/Timeouts erwartbar und ergeben `status=fail`.

Daily-Orchestrierung (Scan + Live + Summary + Status-Pointer):
```powershell
pwsh ./01_SYSTEM/security/secrets_audit/secrets_audit_daily.ps1
pwsh ./01_SYSTEM/security/secrets_audit/secrets_audit_daily.ps1 -SkipLive
```
