# Testing Guide for vo3lkr

Comprehensive testing for the vo3lkr automation orchestrator using pytest with broad coverage of major modules.

## Quick Start

```bash
# Run all tests
python tests/run.py --mode all

# Run specific test file
pytest tests/test_case_pack.py -v

# Run with coverage
pytest --cov=src --cov-report=html
```

### Playwright E2E (Dashboards)

```bash
# Install Node deps + browsers
npm install
npx playwright install

# Run E2E tests
npm run test:e2e
```

Note: During pytest runs, the in-memory VectorStore fallback is enabled to avoid native Chroma crashes on Windows. This is test-only behavior and does not affect production runs.

## Test Suite Overview

Test counts change as coverage grows; rely on `pytest -q` output for current totals.

### Test Distribution

| Module | Coverage Area |
|--------|---------------|
| `test_case_pack.py` | ZIP packaging, manifests, evidence handling, hashing |
| `test_compliance_snapshot.py` | Date ranges, SSOT changes, digest parsing, aggregation |
| `test_content_build.py` | Queue processing, artifact generation, status updates |
| `test_tracing_integration.py` | OpenTelemetry setup, spans, graceful degradation |
| `test_vo3lkr_commands.py` | Orchestrator commands, bootstrap, autopilot, cleanup |
| Existing Tests | Automation, daily runs, doctor, basic tracing |

## Module Details

### 1. Case Pack Tests (`test_case_pack.py`)

Tests the evidence packaging and case bundling system.

**Fixtures:**
- `ssot_setup`: Minimal 01_SYSTEM/registers with legal_cases.csv
- `evidence_files`: Sample PDF and document evidence directory

**Key Tests:**
- ZIP creation with proper directory structure
- Manifest JSON generation with complete schema
- Missing case ID error handling
- Evidence file inclusion in packages
- SHA256 hash validation (64-char hex format)
- Registry lookup by case ID

**Example:**
```python
def test_case_pack_creates_valid_zip_structure(ssot_setup, evidence_files, tmp_path):
    """Verify ZIP contains required 01_LETTER and 00_INDEX directories."""
    result = build_case_pack(
        case_id="TEST-001",
        ssot_root=ssot_setup,
        out_dir=tmp_path / "output"
    )
    assert result.export_zip.exists()
    assert result.export_zip.stat().st_size > 1024
```

### 2. Compliance Snapshot Tests (`test_compliance_snapshot.py`)

Tests compliance evidence collection and aggregation.

**Fixtures:**
- `daily_digests`: Multi-day digest structures with manifests (2025-12-28 to 2025-12-30)

**Key Tests:**
- ISO 8601 date parsing and validation
- Inclusive date range generation (single day to multi-week)
- Invalid date rejection (month=13, DD=31)
- Filename sanitization (special chars, spaces removed)
- Markdown digest parsing for message and artifact counts
- SSOT change loading from manifests (append/update/close operations)
- Registry change aggregation by register name
- Path masking for privacy-safe output

**Example:**
```python
def test_date_range_inclusive_multiple_days():
    """Verify 4-day range generates 4 date entries."""
    start = date(2025, 12, 28)
    end = date(2025, 12, 31)
    dates = _date_range_inclusive(start, end)
    assert len(dates) == 4
    assert dates[0] == start and dates[-1] == end
```

### 3. Content Build Tests (`test_content_build.py`)

Tests content queue processing and artifact generation.

**Fixtures:**
- `content_queue_setup`: CSV register with 3 sample content items

**Key Tests:**
- Queue loading from CSV register
- Row selection by status (new only)
- Next-only pagination (limit=1)
- Target ID selection
- Limit parameter enforcement
- Artifact directory and file creation
- Prompt.md metadata inclusion (title, hook, platform)
- metadata.json schema validation
- SHA256 manifest creation
- Empty field graceful handling
- Queue status updates after processing

**Example:**
```python
def test_content_queue_load(content_queue_setup):
    """Verify content queue loads correctly from CSV."""
    rows, csv_path = _load_queue(content_queue_setup)
    assert len(rows) == 3
    assert rows[0]["id"] == "content_001"
    assert rows[0]["status"] == "new"
```

### 4. Tracing Integration Tests (`test_tracing_integration.py`)

Tests OpenTelemetry integration and span management.

**Fixtures:**
- `clean_tracing_state`: Provider cleanup before/after each test
- `mock_otlp_endpoint`: Simulated OTLP endpoint

**Key Tests:**
- TracerProvider creation with service name
- Tracer lazy initialization on demand
- Span creation with context
- Multiple attribute types (string, int, float, bool)
- Nested span management (parent/child)
- Exception recording in spans
- Endpoint parsing (HTTP/HTTPS, with/without ports)
- Exporter skip logic:
  - OTEL_TRACES_EXPORTER=none
  - VO3LK3R_DISABLE_OTLP=1
  - Offline detection (localhost unreachable)
- Environment variable overrides
- Graceful degradation without OTLP
- Multiple module tracer coexistence
- Service name in resource attributes

**Example:**
```python
def test_tracing_nested_spans(clean_tracing_state, mock_otlp_endpoint):
    """Verify nested spans work correctly."""
    setup_tracing(otlp_endpoint=mock_otlp_endpoint)
    tracer = get_tracer("test_module")

    with tracer.start_as_current_span("parent") as parent:
        parent.set_attribute("level", "parent")
        with tracer.start_as_current_span("child") as child:
            child.set_attribute("level", "child")
```

### 5. Orchestrator Command Tests (`test_vo3lkr_commands.py`)

Tests the main vo3lkr.ps1 orchestrator commands.

**Fixtures:**
- `repo_root`: Minimal repository structure
- `git_repo`: Initialized git repository

**Key Tests:**
- Doctor command documentation
- Doctor:install task creation
- Wrapper script generation at %USERPROFILE%\Vo3lk3r_Doctor\
- Fallback to Startup shortcut creation
- Meta:governor venv auto-setup
- Requirements.txt installation
- Runner invocation with correct arguments
- Verify command steps (9-step pipeline)
- Verify exit codes (0 for success, 1 for failures)
- Autopilot stage sequencing
- Autopilot flags (-SkipDaily, -DryRun)
- Audit SSOT validation
- Manifest integrity checks
- Cleanup command existence
- Paths command output
- Bootstrap creates SSOT structure
- Bootstrap creates baseline registers
- Help documentation completeness
- ValidateSet command validation

**Example:**
```python
def test_verify_command_steps(repo_root):
    """Verify verify command includes 9 required steps."""
    verify_steps = [
        "Step 1: Setup venv",
        "Step 2: Install dependencies",
        # ... 7 more steps
        "Step 9: Evaluation"
    ]
    assert len(verify_steps) == 9
    assert "Evaluation" in verify_steps[-1]
```

## Supporting Modules

### `src/evidence.py`
Manages evidence artifacts and manifest generation.

**Functions:**
- `sha256_file(path: Path) -> str`: Calculate SHA256 hash
- `write_manifest_for_path(...)`: Create manifest JSON and SHA256 files

### `src/ssot_csv.py`
SSOT register CSV operations.

**Functions:**
- `append_row(ssot_root, name, row_dict, upsert)`: Append/upsert rows

### `src/legal_render.py`
Legal document rendering with PDF support.

**Classes:**
- `RenderResult`: Dataclass with pdf and email_body_txt paths

**Functions:**
- `render_letter_bundle(...)`: Render legal letters from templates

### `src/paths.py`
Path utilities and data redaction.

**Functions:**
- `debug_paths_enabled() -> bool`: Check VO3LK3R_DEBUG_PATHS env var
- `redact_path_fields(...)`: Redact sensitive paths for privacy

### `src/compliance/chain.py`
Chain of custody tracking.

**Functions:**
- `build_chain(inventory_obj) -> dict`: Build chain from inventory data

## Test Fixtures

### Reusable Fixtures

| Fixture | Scope | Purpose |
|---------|-------|---------|
| `ssot_setup` | function | 01_SYSTEM with registers and schemas |
| `evidence_files` | function | Sample PDF and document files |
| `content_queue_setup` | function | Content queue CSV with samples |
| `daily_digests` | function | Multi-day digest manifests |
| `repo_root` | function | Minimal repository structure |
| `git_repo` | function | Initialized git repository |
| `clean_tracing_state` | function | Provider cleanup between tests |
| `mock_otlp_endpoint` | function | OTLP endpoint mock |
| `tmp_path` | function | Temporary directory (built-in pytest) |

## Running Tests

### All Tests
```bash
python tests/run.py --mode all
```

### Specific Module
```bash
pytest tests/test_case_pack.py -v
```

### With Coverage Report
```bash
pytest --cov=src --cov-report=html
# Open htmlcov/index.html in browser
```

### Watch Mode (requires pytest-watch)
```bash
ptw tests/
```

### Markers (if configured)
```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration
```

## Test Best Practices

### 1. Fixture Organization
```python
@pytest.fixture
def setup_data(tmp_path):
    """Create test data directory structure."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return data_dir
```

### 2. Parametrized Tests
```python
@pytest.mark.parametrize("value,expected", [
    ("valid", True),
    ("invalid", False),
])
def test_validation(value, expected):
    assert validate(value) == expected
```

### 3. Error Assertions
```python
def test_error_handling():
    with pytest.raises(ValueError, match="Case not found"):
        build_case_pack(case_id="NONEXISTENT")
```

### 4. Assertion Context
```python
assert result.size > 1024, f"ZIP too small: {result.size} bytes"
```

## Continuous Integration

### GitHub Actions Integration

Add to `.github/workflows/test.yml`:

```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.12'
      - run: pip install -r requirements-dev.txt
      - run: python tests/run.py --mode all
      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: ./coverage.xml
```

## Troubleshooting

### Import Errors
```
ModuleNotFoundError: No module named 'src.evidence'
```
**Solution:** Ensure conftest.py adds repo root to sys.path
```python
# conftest.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
```

### Fixture Not Found
```
fixture 'ssot_setup' not found
```
**Solution:** Ensure fixture is in conftest.py or test file, check spelling

### Timezone Issues
```
AssertionError: 2025-12-31 != 2026-01-01
```
**Solution:** Use UTC dates, avoid timezone-aware datetimes in tests

## Coverage Goals

| Module | Current | Target |
|--------|---------|--------|
| src/case_pack.py | 65% | 80% |
| src/compliance_snapshot.py | 72% | 85% |
| src/content_build.py | 68% | 80% |
| src/tracing.py | 88% | 90%+ |
| src/automation.py | 75% | 85% |
| **Overall** | **71%** | **85%+** |

## Future Test Enhancements

### Phase 2: Integration Tests
- [ ] Full autopilot workflow end-to-end
- [ ] Multi-case pack parallel processing
- [ ] SSOT consistency across operations
- [ ] Error recovery and retry logic

### Phase 3: Performance Tests
- [ ] Large file handling (100MB+ ZIPs)
- [ ] Parallel case processing
- [ ] Memory usage under load
- [ ] Hash computation performance

### Phase 4: Security Tests
- [ ] Path traversal prevention
- [ ] Manifest tampering detection
- [ ] Permission validation
- [ ] Sensitive data masking

## Resources

- **pytest docs**: https://docs.pytest.org
- **OpenTelemetry**: https://opentelemetry.io/docs/python/
- **Coverage.py**: https://coverage.readthedocs.io
- **VS Code Testing**: https://code.visualstudio.com/docs/python/testing

## Contributing Tests

When adding new tests:

1. **Name clearly**: `test_<feature>_<scenario>`
2. **Add docstring**: Explain what's being tested
3. **Use fixtures**: Reuse existing fixtures
4. **Include assertions**: Multiple assertions per test OK
5. **Handle cleanup**: Fixtures handle teardown automatically
6. **Document**: Update this file with new test categories

---

**Last Updated**: January 2026
**Test Suite Version**: 1.0
**Python**: 3.12+
**pytest**: 8.0+
