# Runbook – Safety Gates (DE)

## Pflichtregeln
1) Autopilot-Kill-Switch
- Wenn `AUTOPILOT_OFF=1` → keine Actions.

2) Allowlist
- Der Manager darf nur Pfade nutzen, die in `allowlist_bases` stehen.

3) Keine Secrets
- Nie Tokens/Keys in YAML oder Logs schreiben.
- Secrets nur in `.env.local` und diese Datei **nicht committen**.

4) Shell-Kommandos standardmäßig blockiert
- `shell_command` ist nur erlaubt, wenn `allow_shell: true` UND zusätzlich ein globales Flag gesetzt ist.
- Empfehlung: erst mal nur `plugin_call` nutzen.

## Eskalation (wann stoppen)
- Task scheitert 3× hintereinander → Task automatisch pausieren
- Bei "suspicious path" (nicht in Allowlist) → STOP + Log
