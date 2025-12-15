# Auto-Patch-Workflow für vo3lkr-setup-check

## Übersicht
Dieser Workflow ermöglicht das automatische Anwenden von Patches (.patch-Dateien) und Testen der Änderungen mit 1 Klick in VS Code.

## Schritte
1. **Patch erstellen**: Änderungen im Code machen, dann `git diff [Datei] > patches/[name].patch`.
2. **VS Code Task ausführen**: "Apply Patch & Test" (Terminal > Run Task) – wendet Patch an und testet Automation.
3. **Prüfen**: Neuer Report in `output/` mit aktuellem Timestamp bestätigt Erfolg.

## Beispiel
- Patch: `example.patch` (fügt Kommentar zu main.py hinzu).
- Test: `python main.py --input data/input.txt` erzeugt neuen Report.

## Hinweise
- Patch nur für saubere Änderungen verwenden.
- Bei Fehlern: `git checkout -- [Datei]` zum Zurücksetzen.
