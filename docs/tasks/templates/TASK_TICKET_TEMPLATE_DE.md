# TASK TICKET (Start-Template)

**Ziel:**  
…

**Scope (Grenzen):**  
- In Scope: …
- Out of Scope: …

**Definition of Done (DoD):**  
- [ ] …
- [ ] …

**Priorität:** P0 / P1 / P2

**Deadline (Europe/Berlin):** YYYY-MM-DD HH:MM

**Risiko-Level:** Low / Med / High  
**Risk Drivers:** Secrets / Publish / External Calls / Data Loss / Legal

**Gates (hart):**
- Secrets: keine Werte im Chat/Logs, nur Key-Namen
- Kill-Switch: `AUTOPILOT_OFF=1` blockiert Autopilot/Write-Actions
- Allowlist: nur erlaubte Pfade/Kommandos/Actions
- Tests: mind. `smoke` vor “Done”
- Rollback: `git restore` / `git reset --hard` Plan klar

**Inputs/Assets (Pfade/Links):**
- …

**Outputs/Artefakte (erwartet):**
- …

**Notes/Constraints:**
- …
