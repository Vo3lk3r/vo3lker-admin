# Azure OpenAI Setup für Semantic Quality Evaluator

## Übersicht

Der **Semantic Quality Evaluator** in Phase 4 benötigt **optional** Azure OpenAI-Credentials für Claude Sonnet 4. Ohne Credentials läuft der Evaluator im **Fallback-Mode** mit Code-basierten Heuristiken.

**Empfehlung**: Nur Setup, wenn du:
- ✅ Azure-Account hast
- ✅ Budget für API-Calls hast (~0,50 € pro 50 Evaluations)
- ✅ Erweiterte semantische Bewertung brauchst (aktuell: 78,4% Pass-Rate)

---

## 1. Azure OpenAI Service erstellen

### 1.1 Azure Portal öffnen
1. Gehe zu [https://portal.azure.com](https://portal.azure.com)
2. Melde dich mit deinem Microsoft-Account an
3. Erstelle ein **neue Ressource** (+ New)

### 1.2 Ressource konfigurieren
```
Service: Azure OpenAI
Resource Group: (neu oder existierend) vo3lkr-ai
Region: West Europe / East US 2 (Verfügbarkeit prüfen!)
Pricing Tier: Standard
```

**Wichtig**: Nicht alle Regions unterstützen Claude Sonnet 4. Prüfe [Model Availability](https://learn.microsoft.com/en-us/azure/ai-services/openai/concepts/models).

### 1.3 Deployment erstellen
Nach Ressourcen-Erstellung:
1. Gehe zu **Deployments**
2. Klick **Create new deployment**
3. Konfiguriere:
   ```
   Deployment name: claude-sonnet-4
   Model name: Claude 3.5 Sonnet (oder verfügbare Version)
   Model version: (Latest)
   Tokens per minute rate limit: 50,000 (mindestens)
   ```

---

## 2. Credentials auslesen

### 2.1 Keys & Endpoint
Gehe zu **Keys and Endpoint** in deiner Azure OpenAI Ressource:

```
Endpoint (kopieren):    https://<resource-name>.openai.azure.com/
Key 1 oder Key 2:       <your-api-key>
```

Beispiel:
```
AZURE_OPENAI_ENDPOINT=https://mein-ai-service.openai.azure.com/
AZURE_OPENAI_API_KEY=sk-...xyz123...
```

---

## 3. Credentials lokal setzen

### 3.1 PowerShell (empfohlen für Projekt)
In deiner `.env` oder vor `vo3lkr.ps1` verify:

```powershell
# .env Datei (nicht ins Git!)
$env:AZURE_OPENAI_ENDPOINT = "https://mein-ai-service.openai.azure.com/"
$env:AZURE_OPENAI_API_KEY = "sk-...xyz123..."

# Dann verify starten:
pwsh ./vo3lkr.ps1 verify
```

### 3.2 Windows Environment Variable (system-weit)
1. Drücke **Win + X**, wähle **System**
2. Gehe zu **Advanced** → **Environment Variables**
3. Klick **New** unter User Variables:
   - Name: `AZURE_OPENAI_ENDPOINT`
   - Value: `https://mein-ai-service.openai.azure.com/`
4. Wiederholen für `AZURE_OPENAI_API_KEY`
5. **PowerShell neu starten** (damit Variables geladen werden)

### 3.3 GitHub Actions (für CI/CD)
Siehe Abschnitt **GitHub Actions** weiter unten.

---

## 4. Testen der Credentials

### 4.1 Lokal testen
```powershell
cd c:\Users\volke\Vo3lk3r\02_PROJECTS\vo3lkr-setup-check

# Setze vars:
$env:AZURE_OPENAI_ENDPOINT = "https://mein-service.openai.azure.com/"
$env:AZURE_OPENAI_API_KEY = "sk-..."

# Starte Evaluation:
python eval/evaluation.py --output test_results

# Prüfe output:
cat test_results/evaluation_summary.json | findstr semantic_quality
```

**Erwartetes Ergebnis**:
```json
"semantic_quality": {
  "pass": 40,
  "partial": 0,
  "fail": 11,
  "avg_score": 0.742
}
```

Wenn **pass=0**, dann: Credentials falsch oder Endpoint nicht erreichbar.

### 4.2 Fallback-Mode verifizieren
Wenn Credentials **nicht gesetzt**, läuft der Evaluator trotzdem:

```powershell
# Ohne Credentials:
python eval/evaluation.py --output test_results

# semantic_quality nutzt Code-Heuristiken (keine Claude)
```

---

## 5. Kosten & Limits

### 5.1 Pricing (Stand Jan 2025)
```
Claude 3.5 Sonnet (Input):   $3 per 1M tokens
Claude 3.5 Sonnet (Output):  $15 per 1M tokens

50 Evaluations (~2,000 tokens pro Query):
→ Input: 50 * 2,000 * 0,000003 = $0,30
→ Output: 50 * 500 * 0,000015 = $0,375
→ Total: ~$0,70 pro 50 Evaluations
```

### 5.2 Rate Limits (Azure Standard)
```
Standardmäßig: 50,000 tokens per minute (TPM)
→ Reicht für ~25 parallele Evaluations

Wenn du höhere Concurrency brauchst:
→ Öffne Azure Support Ticket oder erhöhe TPM in Deployment-Settings
```

### 5.3 Budget Alert setzen
In Azure Portal:
1. Gehe zu **Cost Analysis**
2. Setze Alert wenn Kosten > $50/Monat (optional)

---

## 6. GitHub Actions Integration

### 6.1 GitHub Secrets konfigurieren
1. Gehe zu deinem GitHub Repo
2. **Settings** → **Secrets and variables** → **Actions**
3. Klick **New repository secret**:
   - Name: `AZURE_OPENAI_ENDPOINT`
   - Value: `https://mein-service.openai.azure.com/`
4. Wiederholen für `AZURE_OPENAI_API_KEY`

### 6.2 Workflow mit Secrets nutzen
In `.github/workflows/verify.yml`:

```yaml
jobs:
  evaluation:
    runs-on: ubuntu-latest
    env:
      AZURE_OPENAI_ENDPOINT: ${{ secrets.AZURE_OPENAI_ENDPOINT }}
      AZURE_OPENAI_API_KEY: ${{ secrets.AZURE_OPENAI_API_KEY }}
    steps:
      - run: python eval/evaluation.py
```

---

## 7. Troubleshooting

### Problem: "404 Deployment not found"
**Lösung**:
- Prüfe Deployment-Name im Azure Portal
- Stelle sicher, dass Deployment deployed ist (Status: OK)

### Problem: "401 Invalid authentication credentials"
**Lösung**:
- Kopiere API Key nochmal aus Azure Portal (Key 1 oder 2)
- Keine Leerzeichen am Anfang/Ende!
- Prüfe Endpoint-Format: `https://...openai.azure.com/` (mit `/` am Ende)

### Problem: "429 Rate limit exceeded"
**Lösung**:
- Erhöhe Token-Limit in Azure Deployment-Settings
- Oder reduziere parallele Evaluations (siehe eval/runner.py)

### Problem: Semantic Quality Score = 0.0
**Lösung**:
1. Prüfe Environment Variables sind gesetzt:
   ```powershell
   $env:AZURE_OPENAI_ENDPOINT
   $env:AZURE_OPENAI_API_KEY
   ```
2. Falls leer: Neu setzen und PowerShell neu starten
3. Falls gesetzt: Test mit curl:
   ```powershell
   curl -X POST "$env:AZURE_OPENAI_ENDPOINT/deployments/claude-sonnet-4/chat/completions?api-version=2024-08-01-preview" `
     -H "api-key: $env:AZURE_OPENAI_API_KEY" `
     -H "Content-Type: application/json" `
     -d '{"messages":[{"role":"user","content":"Test"}]}'
   ```

---

## 8. Backup-Plan (Ohne Azure OpenAI)

Wenn Azure Setup nicht funktioniert, läuft evaluation.py **trotzdem**:

```
✓ Step Accuracy: Code-basiert (Exit-Codes, Steps)
✓ Data Integrity: Code-basiert (CSV Schema)
✓ Completion Rate: Code-basiert (Pipeline Status)
✓ Semantic Quality: Fallback-Heuristiken (kein Claude)
```

**Fallback Semantic Quality**:
- Nutzt `exit_code` und `status` Felder
- Score = 1.0 wenn beide OK, sonst < 0.8
- ~40–50% Pass-Rate statt 78%

---

## 9. Nächste Schritte

1. ✅ **Lokal testen** (siehe 4.1)
2. ✅ **GitHub Secrets** setzen (siehe 6.1)
3. ✅ **Workflow starten** (siehe GitHub Actions Setup)
4. ✅ **Monitor Costs** in Azure Portal (siehe 5.3)

---

## 10. Support

Bei Fragen:
- Azure Docs: https://learn.microsoft.com/azure/ai-services/openai/
- Repo Issues: https://github.com/Vo3lk3r/vo3lkr-setup-check
- Fallback immer verfügbar (kein Azure nötig)

