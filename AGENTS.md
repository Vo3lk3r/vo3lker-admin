# AGENTS.md - AI Agent Architecture für vo3lkr

## 🎯 Überblick

Das vo3lkr-Projekt ist ein **Automation Orchestrator** mit Multi-Agent-Architektur für Compliance, Testing und Dokumentations-Workflows. Die Agenten orchestrieren komplexe Aufgaben durch Kombination von Python-Automation, PowerShell-Scripting und AI-gestützter Evaluation.

## 🤖 Agent-Übersicht

### 0. **VO3LK3R AI OPERATOR** (`src/agents/implementations.py` → `AIOperatorAgent`) 🚀

**Rolle**: Einheitlicher Einstiegspunkt – automatisches Routing zu spezialisierten Agenten

**Capabilities**:
- Empfängt beliebige natürlichsprachige Anfragen (Deutsch/Englisch)
- Klassifiziert die Anfrage anhand von Keyword-Signalen in eine Domänenkategorie
  (`BEHOERDEN`, `FINANZEN`, `TECH`, `CONTENT`, `SALES`, `GENERAL`)
- Delegiert automatisch an den passenden Spezialagenten
- Gibt das Agent-Ergebnis mit Routing-Metadaten zurück
  (`category`, `agent`, `confidence`)

**Routing-Logik**:
```
Request → _classify_request() → Kategorie + Confidence
          ↓
          BEHOERDEN → LegalNavigatorAgent
          FINANZEN  → FinanceControllerAgent
          TECH      → DevOpsEngineerAgent
          CONTENT   → ContentProducerAgent
          SALES     → FunnelBuilderAgent
          GENERAL   → GeneralistAgent (Fallback)
```

**MCP Tool**: `run_ai_operator(request, context_json?)` – unified entry point

**Tests**: `tests/test_ai_operator.py` (17 Tests: Klassifizierung + Routing)

---

### 0b. **AgentDispatcher** (`src/agents/dispatcher.py`) 🔀

**Rolle**: Meta-Governor-gestütztes End-to-End-Routing zu konkreten Agenten

**Capabilities**:
- Klassifiziert Anfragen via `meta_governor_runner.classify()`
- Berechnet Risiko-Scores und prüft Gate-Bedingungen
- Löst logische Agentennamen (z.B. `LEGAL_NAVIGATOR`) zu konkreten Klassen auf
- Orchestriert Ausführung via `AgentOrchestrator`
- Gibt `DispatchResult` mit vollständigem Workflow-Ergebnis zurück

**Usage**:
```python
dispatcher = AgentDispatcher()
result = await dispatcher.dispatch({
    "case_id": "CASE-001",
    "request": "Jobcenter Widerspruch einlegen, Frist 2 Wochen",
    "flags": {"deadline_present": True},
})
# result.category       → "BEHOERDEN"
# result.gate_required  → True
# result.agents_run     → ["LEGAL_NAVIGATOR"]
# result.workflow_result.success → True
```

**Tests**: `tests/test_agents/test_dispatcher.py` (16 Tests: Registry, Routing, Gate, Sync-Wrapper)

---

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

**Architecture** (Phase 2 Complete):
- **CLI Orchestrator**: `eval/run_evaluators.py` (aggregates all evaluators)
- **Core Mode**: Data Integrity + Completion Rate (fast, ~50ms)
- **Full Mode**: + Step Accuracy + Semantic Quality (~200ms + AI latency)

**Sub-Evaluators**:
1. **Data Integrity Evaluator** (`eval/evaluators/data_integrity.py`)
   - JSON/CSV format validation
   - Manifest field checks (`sha256`, `bytes`, `path`)
   - Cross-file consistency
   - Status: ✅ Implemented, 115/115 tests passing

2. **Completion Rate Evaluator** (`eval/evaluators/completion_rate.py`)
   - Pipeline coverage metrics (70% threshold)
   - Auto-detects expected outputs by query type
   - Glob pattern support (e.g., `statepack*.zip`)
   - Status: ✅ Implemented, 115/115 tests passing

3. **Step Accuracy Evaluator** (`eval/evaluators/step_accuracy.py`)
   - Validates command step sequence correctness
   - Exit code matching (0=success, 1=critical error)
   - Status transition validation (`ok`, `fail`, `skip`, `dryrun`)
   - Status: ✅ Implemented (Phase 1)

4. **Semantic Quality Evaluator** (`eval/evaluators/semantic_quality.py`) ✨
   - **Azure OpenAI (Claude Sonnet 4)** Integration
   - Fallback: Code-based heuristics (exit code + status checks)
   - Scoring: 60% completeness + 40% clarity
   - Status: ✅ **Implemented** (Phase 1), AI backend optional

5. **Performance Governance Evaluator** (`eval/evaluators/performance_governance.py`) 🚀
   - **Phase 8 Addition** (Performance Governance Framework)
   - Checks for P95 latency regressions (1.5x baseline)
   - Validates hashing performance ratio (< 5% of total time)
   - Monitors cache hit rates (warning if < 80%)
   - **Mode**: Warn-only (does not fail build)
   - Status: ✅ **Implemented** (Phase 8), Integration Verified

**Evaluation Modes**:
- **Core Mode** (default): `python -m eval.run_evaluators --query verify_001 --output output/`
- **Full Mode**: `python -m eval.run_evaluators --query verify_001 --output output/ --full`
- **CI Integration**: Step 9 of verify workflow (non-blocking baseline)

**Test Coverage**:
- 2 runner CLI tests (`tests/test_evaluator_runner.py`)
- 2 evaluator smoke tests (`tests/test_evaluators_smoke.py`)
- 4 determinism regression tests (`tests/test_determinism.py`)
- Total: **115/115 tests passing**

**Exit Codes**:
- `0` = All evaluators passed
- `10` = One or more evaluators failed
- `2` = Runtime error (invalid args, missing files)

**Entry Point**:
```powershell
python -m eval.run_evaluators --query verify_001 --output output/ --full
```

**Documentation**: [docs/EVALUATORS.md](docs/EVALUATORS.md)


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

---

## 🧾 Decision Ledger Plugin

### Zweck
- Strategische und risikorelevante Entscheidungen werden append-only in `governance/decisions.jsonl` protokolliert.
- Das Plugin ergänzt die Agentensteuerung, ohne deren Ausführungsautorität zu ändern.

### Relevante Dateien
- `governance/decisions.jsonl`
- `governance/decisions_schema.json`
- `tools/decision_log_append.py`
- `tools/decision_outcome_update.py`
- `codex/META_CODEX_DECISION_LEDGER_PLUGIN_EN.md`
- `docs/decision_policy_DE.md`

### Logging-Pflicht
- Klasse-C-Entscheidungen: Geld, rechtliche Kommunikation, Publikation/Upload, Datenweitergabe, Secrets, irreversible Eingriffe.
- Strategische Änderungen: Policies, Architektur, Agent-Hierarchie, Autopilot-Mode-Toggles, Recovery-Regeln, Mesh/Runtime-Konfig.

### Kein Logging nötig
- Routine-Commits mit geringem Risiko (Formatierung, Tippfehler, kleine Refactors mit einfachem Rollback).

### Nutzung
```powershell
python tools/decision_log_append.py --decision "Kurzbeschreibung" --risk_level LOW --reason "Begründung"
python tools/decision_outcome_update.py --id DEC-YYYY-MM-DD-001 --actual_outcome "Ergebnis" --status CLOSED
```

### Sicherheitsregeln
- Keine Secrets, Tokens oder personenbezogenen Daten im Ledger.
- Nur Pfad-basierte Evidenz referenzieren, keine sensiblen Rohinhalte eintragen.

### Ausgabevorgabe
- Nach erfolgreichem Eintrag: `Entscheidung geloggt: <ID>`.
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
│ Evaluation Agent        │ 115    │ 115     │ 100%   │
│ ├─ Step Accuracy        │ 51     │ 46      │ 90.2%  │
│ ├─ Data Integrity       │ 51     │ 51      │ 100%   │
│ ├─ Completion Rate      │ 51     │ 51      │ 100%   │
│ ├─ Semantic Quality     │ 51     │ 40      │ 78.4%  │
│ └─ Perf. Governance     │ 58     │ 58      │ 100%   │
│ Tracing Observer        │ ~200   │ ~200    │ 100%   │
│ Content Build Agent     │ 12     │ 12      │ 100%   │
└─────────────────────────┴────────┴─────────┴────────┘

### Evaluation Framework Metrics (Phase 8 Complete)
- **Test Suite**: 120/120 tests passing (was 115 at Phase 2)
- **Overall Pass-Rate**: 46.4% baseline (Target: 70%+)
- **Semantic Quality**: 74.2% avg score (Claude Sonnet 4)
- **Performance Baseline**: N=58 runs, Avg Verify=31.90s, P95=46.78s
- **Governance Gate**: Active (Warn-Only), Threshold=47.85s
- **CI Integration**: GitHub Actions quality gates + Performance Check
- **Documentation**: [docs/EVALUATORS.md](docs/EVALUATORS.md) (400+ lines)
- **Determinism**: 4 regression tests validating reproducibility

---

## 🚀 Nächste Schritte

### Agent Roadmap (Updated)

1. **Phase 3: Multi-Agent Orchestration**
   - Parallel agent execution (Compliance + Content Build)
   - Agent-to-agent communication via shared state
   - Distributed tracing across agent boundaries

2. **Advanced Evaluation**
   - Increase pass-rate baseline (current: 46.4% → target: 70%+)
   - Custom evaluator templates for domain-specific checks
   - Real-time evaluation feedback in CLI workflows

3. **Advanced Tracing**:
   - Custom metrics (e.g., Token-Usage für AI-Calls)
   - Distributed Tracing (Multi-Container-Scenarios)
   - Performance profiling integration

4. **Agent Testing**:
   - Unit-Tests für jeden Agent (`tests/test_agents/`)
   - Integration-Tests für Agent-Workflows
   - Chaos engineering for resilience testing

---

## 📚 Referenzen

- **Tracing**: [TRACING.md](TRACING.md) - OpenTelemetry Setup
- **Error Handling**: [ERROR_HANDLING.md](ERROR_HANDLING.md) - Rich Exception Framework (19 error classes, exit codes, patterns)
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

### Error Handling Patterns (Rich Exception Framework)

All agents use the standardized error framework from `src/errors.py` with typed exceptions, exit codes (0-8), and rich context metadata.

**Pattern 1: Compliance Validation (Denylist Check)**
```python
from src.errors import ComplianceError, ErrorContext

def validate_paths(input_path: Path) -> None:
    """Raises ComplianceError if path violates policy."""
    denylist = {"output", "backup", ".git", "__pycache__"}
    if any(part in denylist for part in input_path.parts):
        ctx = ErrorContext(
            file_path=str(input_path),
            operation="denylist_check",
            affected_data={"denylist": sorted(denylist)},
        )
        raise ComplianceError(f"Path in denylist: {input_path}", context=ctx)
```

**Pattern 2: Configuration Validation (CLI Args)**
```python
from src.errors import ConfigError, ErrorContext

def load_config(config_path: str | None) -> dict:
    """Raises ConfigError if config missing or invalid."""
    if not config_path:
        ctx = ErrorContext(
            operation="config_load",
            affected_data={"missing": ["config_path"]},
        )
        raise ConfigError("Missing required config path", context=ctx)

    try:
        config = json.loads(Path(config_path).read_text())
    except json.JSONDecodeError as e:
        ctx = ErrorContext(
            file_path=config_path,
            operation="config_parse",
            affected_data={"error": str(e)},
        )
        raise ConfigError(f"Invalid JSON in {config_path}", context=ctx) from e

    return config
```

**Pattern 3: File I/O with Rich Context**
```python
from src.errors import FileAccessError, ErrorContext, wrap_exception

def read_and_process(file_path: Path) -> str:
    """Wraps file operations with consistent error handling."""
    try:
        return file_path.read_text(encoding="utf-8")
    except PermissionError as e:
        ctx = ErrorContext(
            file_path=str(file_path),
            operation="read_text",
            affected_data={"permission_level": "read"},
        )
        raise wrap_exception(e, FileAccessError, context=ctx)
    except FileNotFoundError as e:
        ctx = ErrorContext(
            file_path=str(file_path),
            operation="read_text",
        )
        raise wrap_exception(e, FileAccessError, context=ctx)
```

**Pattern 4: Agent Entry Point with Exit Codes**
```python
from src.errors import ConfigError, FileAccessError, IOError_

def main() -> int:
    """Entry point with structured error handling and exit codes."""
    try:
        config = load_config(args.config_path)  # May raise ConfigError
        data = read_and_process(config["input_file"])  # May raise FileAccessError
        process_data(data)
        return 0  # ExitCode.SUCCESS
    except ConfigError as e:
        logger.error(f"Configuration error: {e.message}")
        return e.exit_code  # ExitCode.CONFIG (2)
    except FileAccessError as e:
        logger.error(f"File access error: {e.message}")
        if e.context and e.context.file_path:
            logger.error(f"  File: {e.context.file_path}")
        return e.exit_code  # ExitCode.IO (7)
    except FileSystemError as e:
        logger.error(f"IO error: {e.message}")
        return e.exit_code  # ExitCode.IO (7)
    except Exception as e:
        logger.error(f"Unexpected error: {type(e).__name__}: {e}")
        return 1  # ExitCode.UNKNOWN

if __name__ == "__main__":
    import sys
    sys.exit(main())
```

**Exit Code Reference**:
| Exit Code | Error Type | Use Case |
|-----------|-----------|----------|
| 0 | SUCCESS | Normal completion |
| 1 | UNKNOWN | Unexpected exception |
| 2 | CONFIG | Missing/invalid configuration |
| 3 | VALIDATION | Invalid input data |
| 4 | INTEGRITY | Hash/consistency violation |
| 5 | RUNTIME | Execution error during processing |
| 6 | COMPLIANCE | Policy violation (denylist, guardrails) |
| 7 | IO | File access error (permission, missing) |
| 8 | STATE | Invalid state transition |

**Error Categories & Scoring Impact** (Evaluation):
- **CONFIG** (exit 2): User misconfiguration → clarity penalty (-15%)
- **VALIDATION** (exit 3): Bad input → completeness penalty (-20%)
- **INTEGRITY** (exit 4): Data validation passed → clarity bonus (+10%)
- **RUNTIME** (exit 5): Partial execution → completeness penalty (-25%)
- **COMPLIANCE** (exit 6): Clear policy violation → clarity bonus (+10%)
- **IO** (exit 7): Missing resources → completeness penalty (-30%)
- **STATE** (exit 8): Bad state transition → completeness penalty (-20%)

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

**Version**: 1.1.0 (Januar 2026)
**Maintainer**: Vo3lk3r Team
**Repository**: vo3lker-admin (Branch: `fix/audit-guardrails-v2`)
