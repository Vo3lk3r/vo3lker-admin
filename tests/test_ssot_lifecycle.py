"""
Test suite for SSOT lifecycle: Register validation, schema compliance, CSV roundtrips.
"""
import csv
import json
from pathlib import Path

import pytest

from src.ssot_csv import append_row


@pytest.fixture
def ssot_lifecycle_setup(tmp_path):
    """Create a complete SSOT structure with registers and schemas."""
    ssot_root = tmp_path / "01_SYSTEM"
    ssot_root.mkdir()
    
    # Create directories
    (ssot_root / "registers").mkdir()
    (ssot_root / "schemas").mkdir()
    
    # Create schema files
    legal_cases_schema = {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "authority": {"type": "string"},
            "aktenzeichen": {"type": "string"},
            "deadline": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}$"},
            "doc_type": {"type": "string"},
            "status": {"type": "string", "enum": ["open", "ready", "closed"]},
            "created_at": {"type": "string"},
        },
        "required": ["id", "authority", "aktenzeichen", "deadline", "doc_type", "status"],
    }
    
    tasks_schema = {
        "type": "object",
        "properties": {
            "task_id": {"type": "string"},
            "title": {"type": "string"},
            "status": {"type": "string"},
            "assigned_to": {"type": "string"},
        },
        "required": ["task_id", "title", "status"],
    }
    
    deadlines_schema = {
        "type": "object",
        "properties": {
            "deadline_id": {"type": "string"},
            "due_date": {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}$"},
            "priority": {"type": "string"},
            "status": {"type": "string"},
        },
        "required": ["deadline_id", "due_date", "priority", "status"],
    }
    
    # Write schema files
    (ssot_root / "schemas" / "legal_cases.schema.json").write_text(
        json.dumps(legal_cases_schema, indent=2)
    )
    (ssot_root / "schemas" / "tasks.schema.json").write_text(
        json.dumps(tasks_schema, indent=2)
    )
    (ssot_root / "schemas" / "deadlines.schema.json").write_text(
        json.dumps(deadlines_schema, indent=2)
    )
    
    # Create initial registers with headers
    legal_cases_csv = ssot_root / "registers" / "legal_cases.csv"
    legal_cases_csv.write_text(
        "id,authority,aktenzeichen,deadline,doc_type,status,created_at\n"
        "CASE-001,Authority 1,2024-001,2025-12-31,letter,open,2025-01-01T00:00:00\n"
        "CASE-002,Authority 2,2024-002,2025-12-15,email,ready,2025-01-02T00:00:00\n"
    )
    
    tasks_csv = ssot_root / "registers" / "tasks.csv"
    tasks_csv.write_text(
        "task_id,title,status,assigned_to\n"
        "TASK-001,Verify case 1,open,user1\n"
    )
    
    deadlines_csv = ssot_root / "registers" / "deadlines.csv"
    deadlines_csv.write_text(
        "deadline_id,due_date,priority,status\n"
        "DL-001,2025-12-31,P0,open\n"
    )
    
    return ssot_root


def test_ssot_register_headers_match_schema(ssot_lifecycle_setup):
    """Verify CSV headers match schema required fields."""
    schema_path = ssot_lifecycle_setup / "schemas" / "legal_cases.schema.json"
    schema = json.loads(schema_path.read_text())
    required_fields = schema.get("required", [])
    
    csv_path = ssot_lifecycle_setup / "registers" / "legal_cases.csv"
    with csv_path.open("r") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
    
    # All required fields should be in CSV headers
    assert all(field in headers for field in required_fields), \
        f"Missing required fields in CSV: {set(required_fields) - set(headers)}"


def test_ssot_register_header_order_matches_schema(ssot_lifecycle_setup):
    """Verify CSV header order matches schema required order."""
    schema_path = ssot_lifecycle_setup / "schemas" / "legal_cases.schema.json"
    schema = json.loads(schema_path.read_text())
    required_fields = schema.get("required", [])
    
    csv_path = ssot_lifecycle_setup / "registers" / "legal_cases.csv"
    with csv_path.open("r") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
    
    # Required fields should be at the start in correct order
    actual_prefix = headers[:len(required_fields)]
    assert actual_prefix == required_fields, \
        f"Header order mismatch: expected {required_fields}, got {actual_prefix}"


def test_ssot_register_roundtrip_preserves_data(ssot_lifecycle_setup):
    """Verify CSV data roundtrip (read/write) preserves values."""
    csv_path = ssot_lifecycle_setup / "registers" / "legal_cases.csv"
    
    # Read original data
    with csv_path.open("r") as f:
        original_rows = list(csv.DictReader(f))
    
    # Write data back
    with csv_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=original_rows[0].keys())
        writer.writeheader()
        writer.writerows(original_rows)
    
    # Read again
    with csv_path.open("r") as f:
        roundtrip_rows = list(csv.DictReader(f))
    
    # Should be identical
    assert len(roundtrip_rows) == len(original_rows)
    for orig, roundtrip in zip(original_rows, roundtrip_rows):
        assert orig == roundtrip


def test_ssot_register_append_new_row(ssot_lifecycle_setup):
    """Verify new rows can be appended to register."""
    csv_path = ssot_lifecycle_setup / "registers" / "legal_cases.csv"
    
    # Count rows before
    with csv_path.open("r") as f:
        rows_before = len(list(csv.DictReader(f)))
    
    # Append new row
    new_row = {
        "id": "CASE-003",
        "authority": "Authority 3",
        "aktenzeichen": "2024-003",
        "deadline": "2025-11-30",
        "doc_type": "letter",
        "status": "open",
        "created_at": "2025-01-03T00:00:00"
    }
    
    with csv_path.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=new_row.keys())
        writer.writerow(new_row)
    
    # Verify row count increased
    with csv_path.open("r") as f:
        rows_after = len(list(csv.DictReader(f)))
    
    assert rows_after == rows_before + 1


def test_ssot_schema_validation_required_fields(ssot_lifecycle_setup):
    """Verify schema properly defines required fields."""
    schema_path = ssot_lifecycle_setup / "schemas" / "legal_cases.schema.json"
    schema = json.loads(schema_path.read_text())
    
    required = schema.get("required", [])
    assert len(required) >= 4, "Should have at least 4 required fields"
    assert "id" in required, "id should be required"
    assert "authority" in required, "authority should be required"


def test_ssot_schema_enum_validation(ssot_lifecycle_setup):
    """Verify schema enum constraints exist."""
    schema_path = ssot_lifecycle_setup / "schemas" / "legal_cases.schema.json"
    schema = json.loads(schema_path.read_text())
    
    # Status should have enum constraint
    status_prop = schema["properties"]["status"]
    assert "enum" in status_prop, "status should have enum constraint"
    assert "open" in status_prop["enum"]
    assert "closed" in status_prop["enum"]


def test_ssot_schema_pattern_validation(ssot_lifecycle_setup):
    """Verify schema pattern constraints (date format)."""
    schema_path = ssot_lifecycle_setup / "schemas" / "legal_cases.schema.json"
    schema = json.loads(schema_path.read_text())
    
    # Deadline should have ISO 8601 date pattern
    deadline_prop = schema["properties"]["deadline"]
    assert "pattern" in deadline_prop, "deadline should have pattern constraint"
    assert "\\d{4}-\\d{2}-\\d{2}" in deadline_prop["pattern"], \
        "Should enforce YYYY-MM-DD format"


def test_ssot_all_registers_exist(ssot_lifecycle_setup):
    """Verify all baseline registers are present."""
    registers_dir = ssot_lifecycle_setup / "registers"
    
    required_registers = [
        "legal_cases.csv",
        "tasks.csv",
        "deadlines.csv"
    ]
    
    for register in required_registers:
        path = registers_dir / register
        assert path.exists(), f"Missing register: {register}"


def test_ssot_all_schemas_exist(ssot_lifecycle_setup):
    """Verify all schema files are present."""
    schemas_dir = ssot_lifecycle_setup / "schemas"
    
    required_schemas = [
        "legal_cases.schema.json",
        "tasks.schema.json",
        "deadlines.schema.json"
    ]
    
    for schema_file in required_schemas:
        path = schemas_dir / schema_file
        assert path.exists(), f"Missing schema: {schema_file}"


def test_ssot_schema_is_valid_json(ssot_lifecycle_setup):
    """Verify schema files are valid JSON."""
    schemas_dir = ssot_lifecycle_setup / "schemas"
    
    for schema_file in schemas_dir.glob("*.json"):
        content = schema_file.read_text()
        try:
            parsed = json.loads(content)
            assert "type" in parsed, f"Schema missing 'type': {schema_file.name}"
            assert "properties" in parsed, f"Schema missing 'properties': {schema_file.name}"
        except json.JSONDecodeError as e:
            pytest.fail(f"Invalid JSON in {schema_file.name}: {e}")


def test_ssot_register_data_types(ssot_lifecycle_setup):
    """Verify register CSV data matches expected types."""
    csv_path = ssot_lifecycle_setup / "registers" / "legal_cases.csv"
    schema_path = ssot_lifecycle_setup / "schemas" / "legal_cases.schema.json"
    schema = json.loads(schema_path.read_text())
    
    with csv_path.open("r") as f:
        rows = list(csv.DictReader(f))
    
    # Verify each row has required fields (all are strings in CSV)
    for row in rows:
        for field in schema["required"]:
            assert field in row, f"Missing field {field} in row"
            assert isinstance(row[field], str), f"Field {field} should be string"


def test_ssot_date_format_validation(ssot_lifecycle_setup):
    """Verify dates in registers match YYYY-MM-DD format."""
    import re
    
    csv_path = ssot_lifecycle_setup / "registers" / "legal_cases.csv"
    date_pattern = r"^\d{4}-\d{2}-\d{2}$"
    
    with csv_path.open("r") as f:
        rows = list(csv.DictReader(f))
    
    for row in rows:
        deadline = row.get("deadline", "")
        assert re.match(date_pattern, deadline), \
            f"Invalid date format: {deadline}. Expected YYYY-MM-DD"


def test_ssot_no_extra_columns_before_required(ssot_lifecycle_setup):
    """Verify no extra columns before required fields."""
    schema_path = ssot_lifecycle_setup / "schemas" / "legal_cases.schema.json"
    schema = json.loads(schema_path.read_text())
    required = schema["required"]
    
    csv_path = ssot_lifecycle_setup / "registers" / "legal_cases.csv"
    with csv_path.open("r") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
    
    # Required fields should be at the start without interruption
    for i, required_field in enumerate(required):
        assert headers[i] == required_field, \
            f"Expected {required_field} at position {i}, got {headers[i]}"


def test_ssot_register_uniqueness_of_ids(ssot_lifecycle_setup):
    """Verify register IDs are unique (no duplicates)."""
    csv_path = ssot_lifecycle_setup / "registers" / "legal_cases.csv"
    
    with csv_path.open("r") as f:
        rows = list(csv.DictReader(f))
    
    ids = [row["id"] for row in rows]
    assert len(ids) == len(set(ids)), f"Duplicate IDs found: {[id for id in ids if ids.count(id) > 1]}"


def test_ssot_append_row_creates_new_register(ssot_lifecycle_setup):
    """Verify append_row creates new register if missing."""
    new_csv_path = ssot_lifecycle_setup / "registers" / "new_register.csv"
    
    # Register should not exist yet
    assert not new_csv_path.exists()
    
    # Create new register with append_row
    new_row = {
        "id": "NEW-001",
        "value": "test"
    }
    
    append_row(
        ssot_root=ssot_lifecycle_setup,
        name="new_register",
        row_dict=new_row,
        upsert=False
    )
    
    # Now it should exist
    assert new_csv_path.exists()
    
    # And contain our row
    with new_csv_path.open("r") as f:
        rows = list(csv.DictReader(f))
    
    assert len(rows) == 1
    assert rows[0]["id"] == "NEW-001"


def test_ssot_lifecycle_schema_properties_count(ssot_lifecycle_setup):
    """Verify schemas have reasonable property counts."""
    schemas_dir = ssot_lifecycle_setup / "schemas"
    
    for schema_file in schemas_dir.glob("*.json"):
        schema = json.loads(schema_file.read_text())
        props = schema.get("properties", {})
        
        # Should have between 2 and 20 properties (reasonable range)
        assert 2 <= len(props) <= 20, \
            f"{schema_file.name} has {len(props)} properties (expected 2-20)"
