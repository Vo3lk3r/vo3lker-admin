# AGENTS.md - AI Agent Architecture für vo3lkr

## 🎯 Überblick

Das vo3lkr-Projekt ist ein **Automation Orchestrator** mit Multi-Agent-Architektur für Compliance, Testing und Dokumentations-Workflows. Die Agenten orchestrieren komplexe Aufgaben durch Kombination von Python-Automation, PowerShell-Scripting und AI-gestützter Evaluation.

## 🤖 Agent-Übersicht

### 1. **Autopilot Agent** (`src/automation.py`)
**Rolle**: Hauptorchestrierung aller Automation-Tasks

**Capabilities**:
- Verarbeitung von Input-Dateien (`.txt`, Bulk-Processing)
- Report-Generierung mit Timestamping
- Manifest-Creation (SHA256 + Metadaten)
- Tracing-Integration für Observability

**Workflow**:
```
Input → Validation → Processing → Report Generation → Manifest
```

**Entry Point**: `main.py --input data/input.txt --out output`

---

### 2. **Compliance Agent** (`src/compliance_snapshot.py`)
**Rolle**: Compliance-Checks & Audit-Trail-Generierung

**Capabilities**:
- Prüfung von Dateien gegen Guardrails (z.B. `patches/` max 25MB)
- Snapshot-Erstellung für regulatorische Nachweise
- Integration mit `case_pack.py` für Evidence-Bundles

**Guardrails**:
- Patch-Größe-Limit: 25 MB (Override via `VO3LK3R_PATCH_MAX_MB`)
- Line-Ending-Normalisierung (LF via `.gitattributes`)

---

### 3. **Evaluation Agent** (`eval/runner.py`)
**Rolle**: Qualitätssicherung durch Multi-Evaluator-Framework

**Sub-Evaluators**:
1. **Step Accuracy Evaluator** (`eval/evaluators/step_accuracy.py`)
   - Prüft korrekte Ausführung von Pipeline-Steps
   - Status: 5 pass, 41 partial (90.2% baseline)

2. **Data Integrity Evaluator** (`eval/evaluators/data_integrity.py`)
   - Validiert Manifest-Hashes, File-Existenz
   - Status: Needs implementation (0/0/0)

3. **Completion Rate Evaluator** (`eval/evaluators/completion_rate.py`)
   - Misst Task-Completion gegen erwartete Outputs
   - Status: Needs implementation (0/0/0)

4. **Semantic Quality Evaluator** (`eval/evaluators/semantic_quality.py`) ✨
   - **Azure OpenAI (Claude Sonnet 4)** Integration
   - Fallback: Code-basierte Heuristics
   - Scoring: 60% Completeness + 40% Clarity
   - Status: **40 pass, 11 fail (78.4% quality)**

**Evaluation Modes**:
- CI/CD Integration via `vo3lkr.ps1` (Step 9)
- Non-blocking: Warnung bei Pass-Rate < 30%
- Test Dataset: **50 Scenarios** + 51 Responses

**Entry Point**:
```powershell
& .\.venv\Scripts\python.exe eval\runner.py
```

---

### 4. **Tracing Observer Agent** (`src/tracing.py`)
**Rolle**: Observability & Performance-Monitoring

**Capabilities**:
- OpenTelemetry Integration
- OTLP Export zu AI Toolkit Collector (`http://localhost:4318`)
- Span-Creation für Tasks, Sub-Operations, Fehler
- Performance-Metriken (Task-Duration, Throughput)

**Integration Pattern**:
```python
from src.tracing import trace_operation

with trace_operation("task_name", {"key": "value"}):
    # ... automation logic ...
```

**Visualisierung**: VS Code AI Toolkit Trace Viewer

---

### 5. **Content Build Agent** (`src/content_build.py`)
**Rolle**: Dokumentations- & Report-Assembly

**Capabilities**:
- Aggregation von Multi-Source-Daten
- Template-basierte PDF-Generierung (via `src/vo3lkr_template_pdf.py`)
- Integration mit `case_pack.py` für Evidence-Bundles

**Templates** (`templates/`):
- `behoerde.json`: Behörden-Stammdaten
- `produkt.json`: Produkt-Metadaten
- `report.json`: Report-Strukturen

---

### 6. **CI/CD Orchestrator** (`vo3lkr.ps1`)
**Rolle**: Multi-Stage Pipeline Management

**Commands**:
- `verify`: 9-Step-Check (Setup, Tests, Evaluation)
- `autopilot`: Vollautomatischer Workflow (Bootstrap → Audit)
- `audit`: Compliance-Snapshot + Manifest-Validation
- `doctor`: Diagnostics & Health-Check

**Step 9 - Evaluation Integration**:
```powershell
& $venvPython eval\runner.py
if ($LASTEXITCODE -eq 0) { Write-Host "✓ Eval pass" }
else { Write-Warning "⚠ Eval metrics below threshold" }
```

---

## 🔄 Agent-Interaktionen

```
┌──────────────────────────────────────────────────────────┐
│                   CI/CD Orchestrator                     │
│                     (vo3lkr.ps1)                         │
└───────────┬──────────────────────────────────────────────┘
            │
            ├─► Autopilot Agent (automation.py)
            │   └─► Tracing Observer (src/tracing.py)
            │
            ├─► Compliance Agent (compliance_snapshot.py)
            │   └─► case_pack.py → Evidence Bundle
            │
            ├─► Content Build Agent (content_build.py)
            │   └─► vo3lkr_template_pdf.py → PDF Reports
            │
            └─► Evaluation Agent (eval/runner.py)
                ├─► Step Accuracy Evaluator
                ├─► Data Integrity Evaluator
                ├─► Completion Rate Evaluator
                └─► Semantic Quality Evaluator
                    └─► Azure OpenAI (Claude Sonnet 4)
```

---

## 📊 Multi-Agent Workflow Beispiel

### Scenario: Vollständiger Autopilot-Run

1. **Bootstrap Phase**
   - CI/CD Orchestrator: Initialisierung
   - Tracing Observer: Setup OpenTelemetry
   - Autopilot Agent: Validiert Input (`data/input.txt`)

2. **Processing Phase**
   - Autopilot Agent: Verarbeitet Input-Dateien
   - Tracing Observer: Records Spans (`process_file`, `write_report`)
   - Compliance Agent: Prüft Guardrails (Patch-Größe)

3. **Output Phase**
   - Autopilot Agent: Schreibt Reports (`output/report_*.txt`)
   - Content Build Agent: Generiert Manifests (`*.manifest.json`)
   - Compliance Agent: Erstellt SHA256-Hashes

4. **Evaluation Phase**
   - Evaluation Agent: Lädt 50-Scenario-Dataset
   - Semantic Quality Evaluator: Ruft Azure OpenAI für 51 Queries
   - Step Accuracy Evaluator: Validiert Pipeline-Outputs
   - CI/CD Orchestrator: Display Metrics (Pass-Rate: 46.4%)

5. **Tracing Phase**
   - Tracing Observer: Export OTLP zu AI Toolkit
   - Visualisierung: VS Code Trace Viewer
   - Performance-Analyse: Task-Duration, Fehlerrate

---

## 🛠️ Agent-Entwicklung

### Neue Agent-Module erstellen

**Template-Struktur**:
```python
# src/my_agent.py
from src.tracing import get_tracer

_tracer = get_tracer(__name__)

def run_agent_task(*, param: str) -> int:
    with _tracer.start_as_current_span("agent_task") as span:
        span.set_attribute("param.value", param)

        # Agent Logic hier
        result = process(param)

        span.set_attribute("result.status", "success")
        return 0  # Exit Code: 0=success, 1=error
```

**Integration in `vo3lkr.ps1`**:
```powershell
function MyCommand {
    Write-Host "→ Running MyAgent..."
    & $venvPython -m src.my_agent --param "value"
    if ($LASTEXITCODE -ne 0) {
        Write-Error "MyAgent failed"
        return 1
    }
    Write-Host "✓ MyAgent completed"
}
```

---

## 🔐 Credentials & Configuration

### Azure OpenAI (Semantic Evaluator)
```powershell
$env:AZURE_OPENAI_ENDPOINT = "https://YOUR_ENDPOINT.openai.azure.com/"
$env:AZURE_OPENAI_API_KEY = "YOUR_API_KEY"
$env:AZURE_OPENAI_DEPLOYMENT = "claude-sonnet-4"  # oder gpt-4o
```

**Fallback**: Wenn Credentials fehlen, nutzt Semantic Evaluator Code-basierte Heuristics (keine AI).

### Tracing Configuration
```python
# src/tracing.py
OTLP_ENDPOINT = "http://localhost:4318"  # AI Toolkit Collector
SERVICE_NAME = "vo3lkr-automation"       # Anpassbar per setup_tracing()
```

---

## 📈 Metriken & Monitoring

### Current Agent Performance (Stand: Januar 2026)

```
┌─────────────────────────┬────────┬─────────┬────────┐
│ Agent                   │ Tasks  │ Success │ Rate   │
├─────────────────────────┼────────┼─────────┼────────┤
│ Autopilot Agent         │ 51     │ 51      │ 100%   │
│ Compliance Agent        │ 51     │ 51      │ 100%   │
│ Evaluation Agent        │ 51     │ 51      │ 100%   │
│ ├─ Step Accuracy        │ 51     │ 46      │ 90.2%  │
│ ├─ Semantic Quality     │ 51     │ 40      │ 78.4%  │
│ └─ Data Integrity       │ 0      │ 0       │ N/A    │
│ Tracing Observer        │ ~200   │ ~200    │ 100%   │
│ Content Build Agent     │ 12     │ 12      │ 100%   │
└─────────────────────────┴────────┴─────────┴────────┘
```

### Evaluation Framework Metrics
- **Overall Pass-Rate**: 46.4% (Target: 70%+)
- **Semantic Quality**: 74.2% avg score (Claude Sonnet 4)
- **Test Scenarios**: 50 queries + 51 responses
- **CI Integration**: Non-blocking (Warning @ <30% pass-rate)

---

## 🚀 Nächste Schritte

### Agent Roadmap

1. **Data Integrity Evaluator**: Implementierung fehlend
   - Manifest-Hash-Validation
   - File-Existenz-Checks
   - Cross-Step-Datenfluss-Validation

2. **Completion Rate Evaluator**: Implementierung fehlend
   - Expected Outputs vs. Actual Outputs
   - Step-Coverage-Metrics

3. **Multi-Agent Workflows**: Orchestrierung erweitern
   - Parallel Agent Execution (z.B. Compliance + Content Build)
   - Agent-zu-Agent Communication via Shared State

4. **Advanced Tracing**:
   - Custom Metrics (z.B. Token-Usage für AI-Calls)
   - Distributed Tracing (Multi-Container-Scenarios)

5. **Agent Testing**:
   - Unit-Tests für jeden Agent (`tests/test_agents/`)
   - Integration-Tests für Agent-Workflows

---

## 📚 Referenzen

- **Tracing**: [TRACING.md](TRACING.md) - OpenTelemetry Setup
- **Evaluation**: [PHASE_4_5_IMPLEMENTATION.md](PHASE_4_5_IMPLEMENTATION.md) - Semantic Evaluator
- **CI/CD**: [vo3lkr.ps1](vo3lkr.ps1) - PowerShell Orchestrator
- **Templates**: [README_TEMPLATES.md](README_TEMPLATES.md) - JSON-Templates

---

## 💡 Best Practices

### Agent Design Principles

1. **Single Responsibility**: Jeder Agent hat eine klare Aufgabe
2. **Tracing-First**: Alle Agents nutzen OpenTelemetry Spans
3. **Fail-Fast**: Exit Codes != 0 bei Fehlern
4. **Idempotenz**: Wiederholte Ausführung = gleiche Ergebnisse
5. **Observability**: Attribute für Debugging (Span-Attributes, Logs)

### Error Handling Pattern

```python
def agent_function() -> int:
    tracer = get_tracer(__name__)

    with tracer.start_as_current_span("agent_function") as span:
        try:
            # Agent Logic
            result = do_work()
            span.set_attribute("status", "success")
            return 0
        except Exception as e:
            span.record_exception(e)
            span.set_attribute("status", "error")
            return 1  # Non-Zero Exit Code
```

---

## ⚙️ Konfiguration

### Agent-spezifische Settings

**Autopilot Agent**:
- `data/input.txt`: Input-Pfad (konfigurierbar via CLI)
- `output/`: Output-Verzeichnis (automatisch erstellt)

**Compliance Agent**:
- `VO3LK3R_PATCH_MAX_MB`: Max Patch-Größe (Default: 25 MB)

**Evaluation Agent**:
- `eval/queries_expanded.json`: Test-Dataset (50 Scenarios)
- `eval/responses_expanded.json`: Expected Outputs (51 Responses)

**Tracing Observer**:
- `OTLP_ENDPOINT`: Collector-URL (Default: `http://localhost:4318`)

---

**Version**: 1.0.0 (Januar 2026)
**Maintainer**: Vo3lk3r Team
**Repository**: vo3lker-admin (Branch: `fix/audit-guardrails-v2`)
