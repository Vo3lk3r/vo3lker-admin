# VS Code Baseline (stabil + schnell)

Dieses ZIP ist ein **sicheres Minimal-Baseline** für Projekte mit **Python + Node/React**.

## 1) So nutzt du es
1. Entpacken in dein Projekt-Root (da, wo `package.json` oder `requirements.txt` liegt).
2. VS Code öffnen -> **File > Open Folder** -> Projektordner wählen.
3. Falls du noch kein Python-venv hast:
   - Terminal öffnen (PowerShell)
   - `python -m venv .venv`
   - `python -m pip install -U pip`
4. In VS Code: `Ctrl+Shift+P` -> **Python: Select Interpreter** -> `.venv` auswählen.

## 2) Was enthalten ist
- `.vscode/settings.json` (Performance-Excludes + stabile Defaults)
- `.vscode/launch.json` (Debug: Python/Node/Chrome)
- `.vscode/tasks.json` (Run/Test/Build)

## 3) Checks
- `python --version`
- `node --version`
- `git --version`
- Debug: Run & Debug -> "Python: current file (venv)" starten
