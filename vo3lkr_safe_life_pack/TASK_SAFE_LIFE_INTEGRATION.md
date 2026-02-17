# TASK — Safe Life Pack Integration (v1)

## A) Kurzfassung (einfach)
Das Ziel ist, die Inhalte aus o3lkr_safe_life_pack in das Repo aufzunehmen und damit ein Backup/Resiliency-, Safety- und Reporting-Framework bereitzustellen. Die Anleitung in START_HERE.md definiert Installation, Daily Routine, Panic Button und Approval Gates; alles wird isoliert in o3lkr_safe_life_pack/ bereitgehalten und dokumentiert, damit die Hauptarchitektur nicht gestört wird.

## B) Ziel(e)
- [x] Safe Life Pack-Inhalte (Safety-Policy, Daily-Routine, Approval Gates, Templates) in den Repo-Ordner übernehmen.
- [ ] Dokumentation und Top-5-Next-Tasks für die Integration erstellen.

## C) Scope (In/Out)
**In Scope**
- Kopieren aller Ordner (SAFE_WORKFLOW, SAFETY, STRUCTURE, BACKUP, DATA, PROMPTS, eports, RISK, 	ools) und Files (GLOBAL_WORK_INSTRUCTION.md, START_HERE.md).
- Operationalisierung via Task-Dokumentation (TASK_SAFE_LIFE_INTEGRATION.md).
**Out of Scope**
- Automatische Aktivierung von Panic Button oder Approval Gates.
- Änderungen an bestehenden Repo-Konfigurationen außerhalb des neuen Ordners.

## D) Kontext / Ist-Zustand (SCAN)
- Relevante Pfade:
  - Desktop-Pack: C:\Users\volke\Desktop\vo3lkr_safe_life_pack.
  - Repo-Ordner: o3lkr_safe_life_pack/.
- Beobachtungen:
  - Pack enthält Sicherheitsleitlinien, Panic-Button-Prozeduren, Approval Gates, Templates und Tools (z. B. SAFE/tools/status.py).
  - SAFE_WORKFLOW/DAILY_3_MINUTE_ROUTINE.md beschreibt einen 4-Schritte-Operator-Check, SAFETY/PANIC_BUTTON.md erklärt den Abschaltmechanismus.
- Annahmen:
  - Inhalte bleiben als Referenz/Manual bestehen, nicht als aktive Automatisierung.

## E) Plan (PLAN)
1) Pack analysieren (done). 2) Kopieren per Copy-Item. 3) Dokumentation (Task + SYSTEM_STATE_REPORT) aktualisieren.

## F) Risiken (vorher)
- Risiko: Safety- und Monitoring-Templates werden mit der aktiven Instanz verwechselt.
  - Impact: Mittel.
  - Mitigation: Ordnernamen klar gestalten (o3lkr_safe_life_pack/SAFE_*), keine automatisierte Einbindung.
- Risiko: Approval-Gates sind nicht mit bestehendem Workflow synchronisiert.
  - Impact: Mittel.
  - Mitigation: Hinweise im Task dokumentieren, dass Live-Workflow nur mit Freigabe startet.

## G) QA-Gates (VALIDATE)
- [ ] G1 Build/Import ok
- [ ] G2 Tests/Smoke
- [x] G3 Observability (Logs/Metrics/Health)
- [x] G4 Security (Secrets/.env/Logs)
- [ ] G5 Docs/Changelog

## H) DoD (Definition of Done)
- [x] Ziele erfüllt + reproduzierbar
- [ ] Changelog (Added/Changed/Fixed/Risks/Next)
- [x] Next Steps notiert
- [x] Keine offenen TODOs ohne Backlog

## I) Umsetzung (EXECUTE)
- Pack wurde ins Repo kopiert; Verzeichnisse (SAFE_WORKFLOW, SAFETY, STRUCTURE, BACKUP, DATA, PROMPTS, reports, RISK, tools) plus GLOBAL_WORK_INSTRUCTION.md und START_HERE.md sind enthalten.
- TASK_SAFE_LIFE_INTEGRATION.md dokumentiert die Schritte, Risiken und nächsten Tasks.
- Alle Assets bleiben in einem isolierten Namespace, so dass keine bestehenden Workflows überschrieben werden.

## J) Ergebnisse (LOG)
### Changelog
- Added: o3lkr_safe_life_pack/ mit Safety-Regeln (Approval Gates, Panic Button), Daily Routine, Backup-/Risk-Anleitungen sowie Operator-Tools und Prompts.
- Changed: Repo-Struktur ergänzt sich um einen zweiten Pack-Ordner neben o3lkr_codex_ultra_pack.
- Fixed: n/a
- Risks: Safety-Assets sind separat und benötigen konzeptionelle Abstimmung, bevor sie live geschaltet werden; Approval-Gates müssen manuell geprüft.
- Next: Siehe Top-5-Tasks unten.

### Dateien geändert/neu
- o3lkr_safe_life_pack/ (neuer Ordner) mit: BACKUP/, DATA/, PROMPTS/, eports/, RISK/, SAFE_WORKFLOW/, SAFETY/, STRUCTURE/, 	ools/, GLOBAL_WORK_INSTRUCTION.md, START_HERE.md, TASK_SAFE_LIFE_INTEGRATION.md.

### Nächste Schritte (Top 5)
1. Review der Safety-Policies (SAFETY/SAFETY_POLICY.md, Approval Gates, Panic Button) mit dem Security-Team und ggf. in docs/policies/ referenzieren.
2. Operationalisieren des Daily 3-Minute Routine-Workflows (SAFE_WORKFLOW/DAILY_3_MINUTE_ROUTINE.md, SAFE/tools/status.py) als Observability-Check.
3. Verknüpfen der Backup- und Risk-Checklisten (BACKUP/, RISK/, STRUCTURE/) mit den Monitoring-Alerts des Hauptsystems.
4. Konsolidierung der Prompts (PROMPTS/) mit zentralen Prompt-Registry-Dateien, ggf. Import in promptops/prompts.json.
5. Abstimmen, ob GLOBAL_WORK_INSTRUCTION.md aus diesem Pack mit der Hauptinstruktion (z. B. CODEX_RUNBOOK) konsolidiert werden soll.
