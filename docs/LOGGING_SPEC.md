# Vo3lk3r Logging Specification

**Status**: Draft
**Version**: 1.0.0
**Date**: 2026-01-22

## 🎯 Overview

This document defines the structured logging contract for the Vo3lk3r Automation Orchestrator. The goal is to ensure all logs are audit-ready, machine-parsable, and traceable across distributed agent runs.

## 📝 Log Event Structure

Every log entry MUST contain the following mandatory fields. Optional fields should be included where relevant.

### Mandatory Fields

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `timestamp` | `string` | ISO 8601 UTC timestamp | `2026-01-22T14:30:00.123Z` |
| `level` | `string` | Log level (uppercase) | `INFO`, `ERROR`, `WARNING` |
| `component` | `string` | Module or Agent name | `compliance_agent`, `eval_runner` |
| `event` | `string` | Unique event identifier (snake_case) | `validation_failed`, `report_generated` |
| `run_id` | `string` | UUIDv4 unique to the CLI execution | `a1b2c3d4-e5f6-...` |
| `message` | `string` | Human-readable description | `Validation failed for input.txt` |

### Optional Fields (Context-Specific)

| Field | Type | Description |
|-------|------|-------------|
| `case_id` | `string` | Identifier for a specific test case |
| `pack_id` | `string` | Identifier for a case pack |
| `duration_ms` | `float` | Duration of an operation in milliseconds |
| `error_code` | `integer` | Exit code or internal error code |
| `path` | `string` | File path related to the event |
| `trace_id` | `string` | OpenTelemetry Trace ID |
| `span_id` | `string` | OpenTelemetry Span ID |

## 📊 Log Levels

| Level | Value | Usage |
|-------|-------|-------|
| `DEBUG` | 10 | Detailed debugging info (payloads, internal state) |
| `INFO` | 20 | General operational events (start, stop, progress) |
| `WARNING` | 30 | Recoverable issues, performance warnings, deprecations |
| `ERROR` | 40 | Failures that affect the current task but might allow partial success |
| `CRITICAL`| 50 | Fatal errors requiring immediate termination |

## 🎨 Output Formats

### CLI (Development / Interactive)
Optimized for human readability.
Format: `[LEVEL] message (key=value)`

```text
[INFO] Processing input file (file=data/input.txt)
[ERROR] Validation failed: File not found (path=data/missing.txt)
```

### CI / Production (Automation)
Optimized for machine parsing (Splunk, ELK, Datadog).
Format: Single-line JSON.

```json
{"timestamp": "2026-01-22T14:30:00.123Z", "level": "INFO", "component": "automation", "event": "process_start", "run_id": "uuid", "message": "Processing input file", "file": "data/input.txt"}
```

## 🔍 Implementation Guidelines

1. **Always use the centralized logger**:
   ```python
   from src.logging_config import get_logger
   logger = get_logger(__name__)
   ```

2. **Pass context as kwargs**:
   ```python
   logger.info("Processing file", event="file_process", path="/tmp/file.txt")
   ```

3. **Do not format strings in the message**:
   *   ❌ Bad: `logger.info(f"Processing {file}")`
   *   ✅ Good: `logger.info("Processing file", path=file)`

## 🚦 Audit Requirements

For compliance-critical events (e.g., generating a snapshot, verifying a hash), the following fields are **REQUIRED**:
*   `event`
*   `run_id`
*   `component`
*   `status` (success/failure)
