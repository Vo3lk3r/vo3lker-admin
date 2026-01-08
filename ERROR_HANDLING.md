# Error Handling Guide - vo3lkr Automation Framework

**Last Updated**: January 2026  
**Version**: 2.0  
**Audience**: Developers, DevOps engineers, QA specialists

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [Error Hierarchy](#error-hierarchy)
3. [Exit Codes](#exit-codes)
4. [Usage Patterns](#usage-patterns)
5. [Rich Error Context](#rich-error-context)
6. [Integration Examples](#integration-examples)
7. [Testing Errors](#testing-errors)
8. [Best Practices](#best-practices)

---

## Quick Start

### Basic Error Handling

```python
from src.errors import FileAccessError, ErrorContext

try:
    content = Path("config.json").read_text()
except FileNotFoundError as e:
    ctx = ErrorContext(
        file_path="config.json",
        operation="read_config",
    )
    raise FileAccessError("Cannot read config file", context=ctx) from e
```

### Exit Codes in Scripts

```python
def main() -> int:
    try:
        # ... automation logic ...
        return 0  # SUCCESS
    except ComplianceError as e:
        logger.error(f"Compliance violation: {e.message}")
        return e.exit_code  # COMPLIANCE_ERROR (6)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return 1  # UNKNOWN_ERROR
```

---

## Error Hierarchy

### Base Class: `Vo3lk3rError`

All vo3lkr errors inherit from `Vo3lk3rError(Exception)`, which provides:
- **message**: Human-readable error description
- **exit_code**: Machine-readable exit code (0-8)
- **category**: Error category (CONFIG, VALIDATION, INTEGRITY, etc.)
- **context**: Optional `ErrorContext` with metadata
- **details**: Optional additional information dict

### Error Categories & Classes

#### 1. **CONFIG** (exit code 2)
Configuration-related errors

```python
class ConfigError(Vo3lk3rError)  # Base config error
    ├── ConfigNotFoundError        # Config file missing
    ├── ConfigInvalidError         # Config content invalid
    └── ConfigMissingFieldError    # Required field missing
```

**Usage**:
```python
from src.errors import ConfigError, ErrorContext

if not settings.ssot_root:
    ctx = ErrorContext(operation="load_config")
    raise ConfigError("Missing SSOT root", context=ctx)
```

#### 2. **VALIDATION** (exit code 3)
Input validation errors

```python
class ValidationError(Vo3lk3rError)  # Base validation error
    ├── SchemaValidationError      # Schema mismatch
    ├── TypeValidationError        # Type mismatch
    └── RangeValidationError       # Value out of range
```

**Usage**:
```python
from src.errors import ValidationError

if int(value) < 0 or int(value) > 100:
    ctx = ErrorContext(
        affected_data={"value": value, "expected_range": "0-100"}
    )
    raise RangeValidationError("Value out of range", context=ctx)
```

#### 3. **INTEGRITY** (exit code 4)
Data integrity and consistency errors

```python
class IntegrityError(Vo3lk3rError)  # Base integrity error
    ├── HashMismatchError          # SHA256 mismatch
    ├── ManifestInvalidError       # Manifest format invalid
    └── MissingArtifactError       # Expected artifact missing
```

**Usage**:
```python
from src.errors import HashMismatchError

if computed_hash != expected_hash:
    ctx = ErrorContext(
        file_path=str(artifact_path),
        affected_data={
            "expected": expected_hash,
            "actual": computed_hash,
        }
    )
    raise HashMismatchError("Hash mismatch", context=ctx)
```

#### 4. **RUNTIME** (exit code 5)
Runtime execution errors

```python
class RuntimeError(Vo3lk3rError)  # Base runtime error
    ├── ExecutionError             # Command execution failed
    └── TimeoutError               # Operation timed out
```

**Usage**:
```python
from src.errors import ExecutionError

try:
    subprocess.run(["cmd"], check=True, timeout=30)
except subprocess.TimeoutExpired as e:
    raise TimeoutError("Command timed out after 30s") from e
```

#### 5. **COMPLIANCE** (exit code 6)
Policy and compliance violations

```python
class ComplianceError(Vo3lk3rError)  # Base compliance error
    ├── GuardrailViolationError    # Guardrail exceeded
    └── AuditTrailError            # Audit trail missing
```

**Usage**:
```python
from src.errors import GuardrailViolationError

MAX_PATCH_SIZE = 25 * 1024 * 1024  # 25 MB

if file_size > MAX_PATCH_SIZE:
    ctx = ErrorContext(
        file_path=str(patch_file),
        affected_data={
            "max_size_mb": 25,
            "actual_size_mb": file_size / (1024 * 1024),
        }
    )
    raise GuardrailViolationError("Patch too large", context=ctx)
```

#### 6. **IO** (exit code 7)
File I/O and resource errors

```python
class IOError_(Vo3lk3rError)  # Base I/O error (note: underscore!)
    ├── FileNotFoundError_         # File not found
    ├── FileAccessError           # Permission denied, etc.
    └── DirectoryNotFoundError    # Directory not found
```

**Usage**:
```python
from src.errors import FileAccessError

try:
    content = file_path.read_text()
except PermissionError as e:
    ctx = ErrorContext(
        file_path=str(file_path),
        operation="read_file",
    )
    raise FileAccessError("Permission denied", context=ctx) from e
```

#### 7. **STATE** (exit code 8)
State machine and dependency errors

```python
class StateError(Vo3lk3rError)  # Base state error
    ├── InvalidStateTransitionError  # Invalid state change
    └── DependencyError             # Dependency not met
```

**Usage**:
```python
from src.errors import InvalidStateTransitionError

if current_state == "completed" and next_state == "pending":
    ctx = ErrorContext(
        affected_data={"current": current_state, "requested": next_state}
    )
    raise InvalidStateTransitionError(f"Cannot go from {current_state} to {next_state}", context=ctx)
```

---

## Exit Codes

| Code | Category | Meaning | Example |
|------|----------|---------|---------|
| 0 | SUCCESS | All OK | Normal completion |
| 1 | UNKNOWN_ERROR | Unexpected error | Uncaught exception |
| 2 | CONFIG_ERROR | Configuration issue | Missing settings |
| 3 | VALIDATION_ERROR | Input validation failed | Bad schema |
| 4 | INTEGRITY_ERROR | Data integrity check failed | Hash mismatch |
| 5 | RUNTIME_ERROR | Execution failed | Subprocess error |
| 6 | COMPLIANCE_ERROR | Policy/guardrail violation | Patch too large |
| 7 | IO_ERROR | File/resource error | Permission denied |
| 8 | STATE_ERROR | State machine error | Invalid transition |

### Using Exit Codes in PowerShell

```powershell
# Capture exit code
& python src/automation.py --input data.txt
$exitCode = $LASTEXITCODE

# Branch on exit code
switch ($exitCode) {
    0 { Write-Host "✓ Success" }
    2 { Write-Error "Configuration error" }
    6 { Write-Error "Compliance violation" }
    7 { Write-Error "File I/O error" }
    default { Write-Error "Unknown error (code: $exitCode)" }
}
```

---

## Usage Patterns

### Pattern 1: Wrapping External Exceptions

```python
from src.errors import wrap_exception, FileAccessError, ErrorContext

try:
    content = path.read_text()
except PermissionError as e:
    ctx = ErrorContext(
        file_path=str(path),
        operation="read_file",
    )
    wrapped = wrap_exception(e, FileAccessError, context=ctx)
    # wrapped preserves original exception chain (e.__cause__ == e)
    raise wrapped from e
```

### Pattern 2: Conditional Error Handling

```python
from src.errors import ComplianceError, ErrorContext

def validate_patch_size(patch_path: Path) -> int:
    """Raise ComplianceError if patch exceeds 25 MB limit."""
    size = patch_path.stat().st_size
    max_bytes = 25 * 1024 * 1024
    
    if size > max_bytes:
        ctx = ErrorContext(
            file_path=str(patch_path),
            operation="size_check",
            affected_data={
                "max_mb": 25,
                "actual_mb": round(size / (1024 * 1024), 2),
            }
        )
        raise ComplianceError(f"Patch exceeds 25 MB limit", context=ctx)
    
    return size
```

### Pattern 3: Error Context with Rich Metadata

```python
from src.errors import IntegrityError, ErrorContext

ctx = ErrorContext(
    file_path="/path/to/artifact",
    line_number=42,
    operation="verify_hash",
    affected_data={
        "expected_hash": "abc123...",
        "actual_hash": "def456...",
        "file_size_bytes": 1024000,
    },
    operator_id="user@example.com",  # Optional: who triggered this
)

raise IntegrityError(
    "SHA256 mismatch during manifest validation",
    context=ctx,
    category=ErrorCategory.INTEGRITY,
)
```

### Pattern 4: Error in Exception Handler

```python
from src.errors import ConfigError, IOError_, ErrorContext, wrap_exception

def load_config() -> dict:
    try:
        with open("config.json") as f:
            return json.load(f)
    except FileNotFoundError as e:
        ctx = ErrorContext(file_path="config.json")
        raise wrap_exception(e, IOError_, context=ctx) from e
    except json.JSONDecodeError as e:
        ctx = ErrorContext(file_path="config.json", line_number=e.lineno)
        raise ConfigError("Invalid JSON in config file", context=ctx) from e
```

---

## Rich Error Context

### ErrorContext Dataclass

```python
@dataclass(frozen=True)
class ErrorContext:
    file_path: str | None = None          # Path to affected file
    line_number: int | None = None        # Line in file (if applicable)
    operation: str | None = None          # What operation failed
    affected_data: dict[str, Any] | None = None  # Context data
    operator_id: str | None = None        # Who triggered this (optional)
```

### Why Rich Context Matters

Context makes debugging and logging easier:

```python
# Without context:
logger.error("Hash mismatch")  # Not helpful!

# With context:
logger.error(f"{error.message} in {error.context.file_path}")
# Output: "SHA256 mismatch in output/report.txt"

# Full context in logs:
logger.debug(f"Error context: {error.context}")
# Output: "ErrorContext(file_path='output/report.txt', 
#          affected_data={'expected': 'abc123', 'actual': 'def456'})"
```

---

## Integration Examples

### Example 1: File Processing with Errors

```python
from pathlib import Path
from src.errors import FileAccessError, HashMismatchError, ErrorContext
from src.evidence import sha256_file, verify_manifest

def process_artifact(artifact_path: Path, manifest_path: Path) -> str:
    """Process artifact and verify manifest."""
    
    # Check file exists
    if not artifact_path.exists():
        ctx = ErrorContext(file_path=str(artifact_path))
        raise FileAccessError(f"File not found: {artifact_path}", context=ctx)
    
    # Compute hash
    try:
        actual_hash = sha256_file(artifact_path)
    except PermissionError as e:
        ctx = ErrorContext(file_path=str(artifact_path), operation="hash_compute")
        raise FileAccessError("Cannot read file", context=ctx) from e
    
    # Verify manifest
    try:
        verify_manifest(artifact_path, actual_hash)
        return actual_hash
    except HashMismatchError as e:
        # Re-raise with additional context
        logger.error(f"Integrity check failed: {e.message}")
        raise
```

### Example 2: CLI Tool with Error Handling

```python
import sys
from pathlib import Path
from src.errors import Vo3lk3rError

def main() -> int:
    try:
        # Main logic here
        result = process_files()
        logger.info(f"✓ Processed {result} files")
        return 0
    except Vo3lk3rError as e:
        # Domain-specific error: use exit code
        logger.error(f"{e.category.name}: {e.message}")
        if e.context:
            logger.debug(f"Context: {e.context}")
        return e.exit_code
    except Exception as e:
        # Unexpected error: generic exit code 1
        logger.error(f"Unexpected error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
```

### Example 3: Configuration Loading with Errors

```python
from src.errors import ConfigError, ConfigNotFoundError, ConfigInvalidError, ErrorContext

def load_settings() -> Settings:
    """Load and validate settings with error handling."""
    
    settings_path = Path("01_SYSTEM/config/settings.yaml")
    
    if not settings_path.exists():
        ctx = ErrorContext(file_path=str(settings_path), operation="load_settings")
        raise ConfigNotFoundError(
            "Settings file not found",
            context=ctx,
        )
    
    try:
        import yaml
        with settings_path.open() as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        ctx = ErrorContext(
            file_path=str(settings_path),
            line_number=e.problem_mark.line if hasattr(e, 'problem_mark') else None,
        )
        raise ConfigInvalidError("Invalid YAML syntax", context=ctx) from e
    
    # Validate required fields
    required = {"ssot_root", "output_dir"}
    if not required.issubset(data.keys()):
        missing = required - set(data.keys())
        ctx = ErrorContext(
            file_path=str(settings_path),
            affected_data={"missing_fields": list(missing)},
        )
        raise ConfigMissingFieldError(
            f"Missing required fields: {missing}",
            context=ctx,
        )
    
    return Settings(**data)
```

---

## Testing Errors

### Unit Test Example

```python
import pytest
from src.errors import FileAccessError, ErrorContext

def test_file_access_error():
    """Test FileAccessError with context."""
    ctx = ErrorContext(file_path="test.txt", operation="read")
    error = FileAccessError("Cannot read", context=ctx)
    
    assert error.message == "Cannot read"
    assert error.exit_code == 7  # IO_ERROR
    assert error.context.file_path == "test.txt"
    assert error.context.operation == "read"

def test_error_with_details():
    """Test error details dict."""
    error = FileAccessError("test", details={"key": "value"})
    assert error.details["key"] == "value"

def test_exception_chaining():
    """Test error chaining preserves traceback."""
    original = ValueError("Original error")
    wrapped = FileAccessError("Wrapped error") from original
    assert wrapped.__cause__ == original
```

### Integration Test Example

```python
def test_automation_denylist_compliance():
    """Test that automation raises ComplianceError for denied paths."""
    from src.automation import run_automation
    from src.errors import ComplianceError
    
    # Try to process from denied directory
    with pytest.raises(ComplianceError):
        run_automation(
            project_root=Path("."),
            input_path_str="output/test.txt",  # 'output' is in denylist
            output_dir_str="temp",
        )
```

---

## Best Practices

### ✅ DO

1. **Always provide context**
   ```python
   # Good
   ctx = ErrorContext(file_path=str(path), operation="read_file")
   raise FileAccessError("Cannot read", context=ctx)
   ```

2. **Chain exceptions to preserve traceback**
   ```python
   # Good
   raise FileAccessError("Wrapped error") from original_exception
   ```

3. **Use specific error classes**
   ```python
   # Good
   raise HashMismatchError("SHA256 mismatch")
   
   # Avoid
   raise Exception("Something went wrong")
   ```

4. **Log before raising**
   ```python
   # Good
   logger.error(f"Failed to read: {error.message}")
   raise error
   ```

5. **Include affected data in context**
   ```python
   # Good
   ctx = ErrorContext(
       affected_data={
           "expected": expected_value,
           "actual": actual_value,
       }
   )
   ```

### ❌ DON'T

1. **Don't swallow exceptions**
   ```python
   # Bad
   try:
       risky_operation()
   except:
       pass
   ```

2. **Don't use generic exceptions**
   ```python
   # Bad
   raise Exception("Error occurred")
   
   # Good
   raise FileAccessError("Cannot access file", context=ctx)
   ```

3. **Don't lose original traceback**
   ```python
   # Bad
   except Exception:
       raise FileAccessError("Wrapped")  # Loses original traceback!
   
   # Good
   except Exception as e:
       raise FileAccessError("Wrapped") from e  # Preserves chain
   ```

4. **Don't ignore context**
   ```python
   # Bad
   raise FileAccessError("File error")
   
   # Good
   raise FileAccessError("File error", context=ErrorContext(file_path=str(path)))
   ```

---

## Evaluation Integration

The semantic quality evaluator uses error categories for enhanced scoring:

```python
from eval.evaluators.semantic_quality import SemanticQualityEvaluator

evaluator = SemanticQualityEvaluator()

result = evaluator(
    query_id="verify_001",
    exit_code=6,  # COMPLIANCE_ERROR
    status="failed",
    command_type="verify",
    output_sample="Patch file exceeds 25 MB limit",
    error_category="COMPLIANCE",  # NEW: Pass error category
)

# Result includes error category scoring adjustments:
print(result)
# {
#     "status": "partial",
#     "score": 0.65,
#     "completeness": 0.75,
#     "clarity": 0.85,  # ← Boosted for clear compliance violation
#     "reason": "Clear policy violation detected [adjusted for COMPLIANCE]",
#     "error_category": "COMPLIANCE",
# }
```

---

## References

- **Source**: [src/errors.py](src/errors.py)
- **Configuration**: [src/config.py](src/config.py)
- **Evidence/Hashing**: [src/evidence.py](src/evidence.py)
- **Tests**: [tests/test_errors.py](tests/test_errors.py)
- **Evaluators**: [eval/evaluators/](eval/evaluators/)

---

**Version History**:
- 2.0 (Jan 2026): Added error category scoring in semantic evaluator
- 1.0 (Jan 2026): Initial error handling framework

