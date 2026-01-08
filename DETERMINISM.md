# Determinism Contract

## CI Enforcement (ci-quality)

Die Determinismus-Regel ist in der CI **hart geprüft**:
- Workflow: `.github/workflows/ci-quality.yml`
- CI führt den Baseline-Determinismus-Test aus und **unsettet Azure-Creds** (z. B. Azure OpenAI), damit keine externen/variablen Abhängigkeiten die Ergebnisse verfälschen.
- Ziel: **Reproduzierbare Outputs** (gleiche Inputs → gleiche Ergebnisse; Timestamps/Run-IDs sind ausgenommen, falls entsprechend implementiert).

### Lokal reproduzieren
Führe denselben Determinismus-Lauf lokal aus, idealerweise ohne Azure/OpenAI Secrets:
1) Env Vars temporär entfernen (PowerShell):
   - `Remove-Item Env:AZURE_OPENAI_API_KEY -ErrorAction SilentlyContinue`
   - `Remove-Item Env:AZURE_OPENAI_ENDPOINT -ErrorAction SilentlyContinue`
   - (falls vorhanden) `Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue`
2) Baseline/Determinismus-Command wie in `ci-quality.yml` ausführen.

Wenn der CI-Step fehlschlägt, gilt das als Regression und muss vor Merge behoben werden.
