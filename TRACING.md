# Tracing Setup für vo3lkr Automation Orchestrator

Dieses Dokument beschreibt, wie Tracing mit OpenTelemetry im vo3lkr-setup-check Codebase eingerichtet und verwendet wird.

## Überblick

**OpenTelemetry** ermöglicht vollständige Observability aller Automation-Tasks:
- **Task-Ausführung**: Trace der verify, autopilot, audit Steps
- **Fehleranalyse**: Automatische Exception-Aufzeichnung in Spans
- **Performanz-Debugging**: Zeitmessungen für lange Operationen
- **Datenfluss-Nachverfolgung**: Track Input→Processing→Output durch die Pipeline

**OTLP Exporter** sendet Traces an AI Toolkit's Collector auf `http://localhost:4318`.

## Setup

### 1. Abhängigkeiten installieren

Die erforderlichen OpenTelemetry-Pakete sind bereits in `requirements.txt`:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Trace Collector starten

Starten Sie den Trace Collector in VS Code:

```powershell
# Im Command Palette (Ctrl+Shift+P):
ai-mlstudio.tracing.open
```

Dies startet den OTLP-Collector und öffnet den Trace Viewer.

### 3. Tracing in Modules aktivieren

Wählen Sie den Integrationsansatz:

#### Ansatz A: Manuelle Setup (für kritische Pfade)

```python
# In case_pack.py oder content_build.py
from src.tracing import setup_tracing, get_tracer, shutdown_tracing

def main():
    setup_tracing(service_name="vo3lkr-case-pack")
    tracer = get_tracer(__name__)

    try:
        with tracer.start_as_current_span("build_casepack") as span:
            span.set_attribute("case.id", case_id)
            # ... bestehender Code ...
    finally:
        shutdown_tracing()
```

#### Ansatz B: Helper Context Manager (empfohlen)

```python
# In Automation-Funktionen
from src.tracing_integration_examples import trace_operation

def run_automation(...):
    with trace_operation("run_automation", {"input_path": str(input_path)}):
        # ... bestehender Code ...
        pass
```

#### Ansatz C: PowerShell Orchestrator Integration

```powershell
# In vo3lkr.ps1 vor Python-Task-Aufrufen
& $venvPython -c @"
from src.tracing import setup_tracing
setup_tracing(service_name='vo3lkr-autopilot')
"@

# Dann Python-Tasks aufrufen
& $venvPython -m src.case_pack ...
```

## Verwendungsmuster

### Basis-Operation Tracing

```python
from src.tracing import get_tracer

tracer = get_tracer(__name__)

with tracer.start_as_current_span("process_file") as span:
    span.set_attribute("file.name", "report.txt")
    span.set_attribute("file.size", 1024)
    # ... operation ...
```

### Verschachtelte Spans (Sub-Operationen)

```python
with tracer.start_as_current_span("main_operation") as main_span:
    main_span.set_attribute("mode", "full")

    # Sub-operation 1
    with tracer.start_as_current_span("stage_1_preparation") as sub_span:
        sub_span.set_attribute("item.count", 10)
        # ...

    # Sub-operation 2
    with tracer.start_as_current_span("stage_2_processing") as sub_span:
        sub_span.set_attribute("processor.type", "csv")
        # ...
```

### Fehleraufzeichnung

```python
with tracer.start_as_current_span("risky_operation") as span:
    try:
        # ... code that might fail ...
    except Exception as e:
        span.record_exception(e)
        span.set_attribute("error", True)
        raise
```

## Umgebungsvariablen

Konfigurieren Sie Tracing-Verhalten über Umgebungsvariablen:

```powershell
# OTLP-Endpoint (lokal oder remote)
$env:OTEL_EXPORTER_OTLP_ENDPOINT = "http://localhost:4318"

# Sampling-Rate (0.1 = 10% der Traces)
$env:OTEL_TRACES_SAMPLER = "traceidratio"
$env:OTEL_TRACES_SAMPLER_ARG = "0.1"

# Custom Headers (z.B. für Auth)
$env:OTEL_EXPORTER_OTLP_HEADERS = "Authorization=Bearer mytoken"

# Timeout für Span-Export
$env:OTEL_EXPORTER_OTLP_TIMEOUT = "5000"
```

## Integration in bestehende Module

Beispiele für die Integration in aktuelle Modules finden Sie in:

- **[src/tracing.py](./src/tracing.py)** - Core Tracing Setup
- **[src/tracing_integration_examples.py](./src/tracing_integration_examples.py)** - Detaillierte Integrationsmuster für:
  - automation.py
  - case_pack.py
  - content_build.py
  - autopilot Orchestrator

## Trace Viewer

Nach dem Start von `ai-mlstudio.tracing.open`:

1. **Trace Explorer** zeigt alle erfassten Traces
2. **Timeline View** visualisiert Span-Hierarchie und Timing
3. **Details Panel** zeigt Span-Attribute, Events und Exceptions

### Nützliche Queries

```
# Alle Spans für einen Service
service.name="vo3lkr-case-pack"

# Spans mit Fehlern
status.code="ERROR"

# Spans mit bestimmtem Attribut
file.name="report.txt"

# Spans länger als 5 Sekunden
duration >= 5s
```

## Best Practices

1. **Setup früh, Shutdown spät**: Rufe `setup_tracing()` zu Beginn auf, `shutdown_tracing()` am Ende
2. **Aussagekräftige Span-Namen**: Verwende Verben + Substantive: "process_file", "build_casepack"
3. **Sichere Attribute**: Verwende keine sensiblen Daten (Passwörter, Tokens) in Attributen
4. **Sampling für Production**: Nutze `OTEL_TRACES_SAMPLER=traceidratio` für große Mengen
5. **Kontextweitergabe**: Die OpenTelemetry SDK verbreitet Kontexte automatisch

## Troubleshooting

### "ModuleNotFoundError: No module named 'opentelemetry'"

```powershell
# Installiere Abhängigkeiten neu
pip install -r requirements.txt
```

### Keine Spans im Trace Viewer

```powershell
# Prüfe, ob Collector läuft
curl http://localhost:4318/v1/traces

# Aktiviere Debug-Logging
$env:OTEL_LOG_LEVEL = "DEBUG"
```

### Spans werden nicht exportiert

```powershell
# Prüfe Endpoint-Konfiguration
$env:OTEL_EXPORTER_OTLP_ENDPOINT  # sollte http://localhost:4318 sein
```

## Weitere Ressourcen

- [OpenTelemetry Python SDK Docs](https://opentelemetry.io/docs/instrumentation/python/)
- [OTLP Specification](https://opentelemetry.io/docs/reference/specification/protocol/)
- [VS Code AI Toolkit Tracing](https://marketplace.visualstudio.com/items?itemName=ms-ai-tools.ai-toolkit)
