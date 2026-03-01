# Runbook – Windows Task Scheduler (DE)

## Ziel
Automation Manager alle X Minuten starten (sicher, ohne Dauerprozess).

## Empfehlung
- Start alle **5 Minuten**
- "Run only when user is logged on" ist ok (für MVP)
- Später: als Dienst/Task mit höherer Stabilität

## Schritte
1) Task Scheduler öffnen → "Create Task..."
2) General
   - Name: `Vo3lk3r_Automations_Manager`
   - "Run with highest privileges" (optional)
3) Triggers
   - New... → Daily → Repeat task every: `5 minutes` → for duration: `1 day`
4) Actions
   - Program/script: `C:\Path\to\python.exe`
   - Add arguments:
     `-m automation_manager.main --once --config C:\Users\volke\Vo3lk3r\...\config\automations.yaml`
   - Start in:
     `C:\Users\volke\Vo3lk3r\...\tools\ai_automations_manager`
5) Conditions
   - Optional: "Start the task only if the computer is on AC power"
6) Settings
   - Allow task to be run on demand: ✅
   - If the task fails, restart every: 5 minutes (optional)

## Kill-Switch
Setze Umgebungsvariable:
- `AUTOPILOT_OFF=1`
Dann schreibt der Manager nur Log und führt keine Actions aus.
