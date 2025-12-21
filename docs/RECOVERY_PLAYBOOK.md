## Recovery Playbook — Statepack (No `.git`)

**Ziel**: Entpackten Statepack ohne Git-Historie verifizieren, ohne dass der Statepack-Build fehlschlägt.

### Schritte (Windows)
1. In einen leeren Ordner entpacken (Statepack-ZIP).
2. Python-Venv erstellen und Requirements installieren:
   - `python -m venv .venv`
   - `.\\.venv\\Scripts\\python.exe -m pip install --upgrade pip setuptools wheel`
   - `.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt`
3. Verify im Recovery-Modus ausführen:
   - `pwsh -NoProfile -ExecutionPolicy Bypass -File .\\vo3lkr.ps1 verify -Smoke -CI`

### Erwartung (PASS)
- Governance / Audit / Tests: **OK**
- STATEPACK: **SKIPPED** (kein Git-Repo erkannt)
- ExitCode: **0**

### Hinweis
Der Statepack-Build benötigt eine Git-Historie und funktioniert nur im echten Repo mit `.git`. Im Recovery-Szenario ist der Skip daher korrekt und gewünscht.
