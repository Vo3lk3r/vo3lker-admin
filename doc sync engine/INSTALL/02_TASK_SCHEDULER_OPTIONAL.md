\
# Optional: Automatischer Lauf (Task Scheduler)

Ziel: 1× täglich Doc-Sync laufen lassen (z. B. 09:00).

1) Aufgabenplanung öffnen → Aufgabe erstellen
2) Trigger: Täglich 09:00
3) Aktion:
   - Programm: `python`
   - Argumente: `<REPO>\FINAL_CORE\DOC_SYNC\doc_sync_engine.py --apply`
   - Starten in: `<REPO>\FINAL_CORE\DOC_SYNC`
4) Haken:
   - „Unabhängig von der Benutzeranmeldung ausführen“ optional
   - „Mit höchsten Privilegien ausführen“ nur wenn nötig (meist nicht)

Not-Aus:
- `AUTOPILOT_OFF` im Repo-Root verhindert Writes.
